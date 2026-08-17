from __future__ import annotations

import ast
import re
from pathlib import Path

from appmap.analysis import record_analysis
from appmap.model import (
    AppModel,
    Component,
    Evidence,
    Function,
    Investigation,
    Relationship,
    new_id,
    stable_id,
)

SOURCE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".java", ".c", ".h",
    ".cpp", ".cc", ".cxx", ".rs", ".go", ".rb", ".php", ".swift", ".kt", ".kts",
    ".sh", ".bash", ".zsh", ".lua", ".dart", ".cs",
}

GENERIC_PATTERNS = [
    re.compile(r"^\s*(?:async\s+)?def\s+(\w+)\s*\("),
    re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\("),
    re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*\("),
    re.compile(r"^\s*(?:func|function)\s+(\w+)\s*\("),
    re.compile(
        r"^\s*(?:(?:public|private|protected|static|async|final|synchronized)\s+)+"
        r"[\w<>\[\],.?]+\s+(\w+)\s*\("
    ),
]


def _function_id(path: Path, name: str, line: int) -> str:
    return stable_id("F", str(path.resolve()), name, line)


def _add(
    model: AppModel,
    name: str,
    kind: str,
    file: Path,
    line: int,
    detail: str,
    confidence: float,
) -> str:
    fid = _function_id(file, name, line)
    model.add_function(
        Function(
            fid,
            name,
            kind,
            str(file),
            line,
            "RESOLVED",
            confidence,
            [Evidence("source", detail, str(file))],
        )
    )
    return fid


def _record_read_failure(model: AppModel, path: Path, exc: Exception) -> None:
    model.add_investigation(
        Investigation(
            new_id("U"),
            "UNKNOWN",
            f"Cannot read source: {path.name}",
            str(exc),
            evidence=[Evidence("filesystem", str(exc), str(path))],
        )
    )


def analyze_path(model: AppModel, target: Path) -> dict[str, int]:
    target = target.resolve()

    files = (
        [target]
        if target.is_file()
        else [
            p
            for p in target.rglob("*")
            if p.is_file() and p.suffix.lower() in SOURCE_EXTENSIONS
        ]
    )

    count = 0
    unresolved = False

    for path in files:
        component_id = stable_id("C", str(path))
        model.add_component(
            Component(
                component_id,
                path.name,
                "source-file",
                str(path),
                "RESOLVED",
                [
                    Evidence(
                        "source",
                        "source file discovered",
                        str(path),
                    )
                ],
            )
        )

        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            _record_read_failure(model, path, exc)
            unresolved = True
            continue

        if path.suffix.lower() == ".py":
            try:
                tree = ast.parse(text, filename=str(path))
            except SyntaxError as exc:
                model.add_investigation(
                    Investigation(
                        new_id("U"),
                        "UNRESOLVED",
                        f"Python parse failed: {path.name}",
                        str(exc),
                        evidence=[
                            Evidence(
                                "parser",
                                "Python AST parse error",
                                str(path),
                            )
                        ],
                    )
                )
                unresolved = True
                continue

            local: dict[str, str] = {}

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    fid = _add(
                        model,
                        node.name,
                        "function",
                        path,
                        node.lineno,
                        f"Python AST definition: {node.name}",
                        1.0,
                    )
                    local[node.name] = fid
                    model.add_relationship(
                        Relationship(
                            fid,
                            component_id,
                            "defined-in",
                            "Python AST",
                        )
                    )
                    count += 1

                elif isinstance(node, ast.ClassDef):
                    cid = stable_id(
                        "C",
                        str(path),
                        node.name,
                        node.lineno,
                    )
                    model.add_component(
                        Component(
                            cid,
                            node.name,
                            "class",
                            str(path),
                            "RESOLVED",
                            [
                                Evidence(
                                    "source",
                                    "Python AST class",
                                    str(path),
                                )
                            ],
                        )
                    )

            for node in ast.walk(tree):
                if (
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name in local
                ):
                    source_id = local[node.name]

                    for child in ast.walk(node):
                        if isinstance(child, ast.Call):
                            called = (
                                child.func.id
                                if isinstance(child.func, ast.Name)
                                else None
                            )

                            if called in local and called != node.name:
                                model.add_relationship(
                                    Relationship(
                                        source_id,
                                        local[called],
                                        "calls",
                                        f"Python AST call in {node.name}",
                                    )
                                )

            continue

        local_names: list[tuple[str, int]] = []

        for line_no, line in enumerate(text.splitlines(), 1):
            for pattern in GENERIC_PATTERNS:
                match = pattern.search(line)

                if match:
                    local_names.append((match.group(1), line_no))

                    fid = _add(
                        model,
                        match.group(1),
                        "function",
                        path,
                        line_no,
                        "generic source pattern",
                        0.65,
                    )

                    model.add_relationship(
                        Relationship(
                            fid,
                            component_id,
                            "defined-in",
                            "generic source pattern",
                        )
                    )

                    count += 1
                    break

        if not local_names and text.strip():
            model.add_investigation(
                Investigation(
                    new_id("U"),
                    "UNRESOLVED",
                    f"No functions recognized: {path.name}",
                    "Source was readable but no supported function pattern was recognized.",
                    evidence=[
                        Evidence(
                            "source",
                            "generic parser found no function definitions",
                            str(path),
                        )
                    ],
                )
            )
            unresolved = True

    status = "UNRESOLVED" if unresolved else "RESOLVED"

    with record_analysis(
        model,
        analyzer="code",
        target=str(target),
        status=status,
        detail=(
            f"Analyzed {len(files)} source file(s); "
            f"identified {count} function(s)."
        ),
    ):
        pass

    return {"files": len(files), "functions": count}
