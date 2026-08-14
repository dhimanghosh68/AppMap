from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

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


SOURCE_SUFFIXES = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
    ".java", ".c", ".h", ".cpp", ".cc", ".cxx", ".rs", ".go",
    ".rb", ".php", ".swift", ".kt", ".kts", ".sh", ".bash",
    ".zsh", ".lua", ".dart", ".cs",
}


def identify_target(target: Path) -> str:
    if target.is_dir():
        return "source-tree"

    if target.suffix.lower() in SOURCE_SUFFIXES:
        return "source-file"

    try:
        head = target.read_bytes()[:16]
    except OSError:
        return "unknown"

    if head.startswith(b"\x7fELF"):
        return "ELF executable"

    if head.startswith(b"MZ"):
        return "PE executable"

    if head.startswith(b"#!"):
        return "script"

    if head[:4] in (
        b"\xfe\xed\xfa\xce",
        b"\xce\xfa\xed\xfe",
        b"\xfe\xed\xfa\xcf",
        b"\xcf\xfa\xed\xfe",
        b"\xca\xfe\xba\xbe",
    ):
        return "Mach-O executable"

    return "file/executable"


def _record_tool_problem(
    model: AppModel,
    *,
    status: str,
    title: str,
    detail: str,
    target: Path,
    tool: str,
    stdout: str = "",
    stderr: str = "",
    exit_code: int | None = None,
) -> None:
    evidence = [
        Evidence(
            "tool",
            f"{tool}: {detail}",
            str(target),
        )
    ]

    if stdout:
        evidence.append(Evidence("stdout", stdout[:10000], tool))

    if stderr:
        evidence.append(Evidence("stderr", stderr[:10000], tool))

    if exit_code is not None:
        evidence.append(Evidence("exit-code", str(exit_code), tool))

    model.add_investigation(
        Investigation(
            new_id("U"),
            status,
            title,
            detail,
            evidence=evidence,
        )
    )


def _tool(
    model: AppModel,
    name: str,
    args: list[str],
    target: Path,
    timeout: float = 10.0,
) -> str | None:
    path = shutil.which(name)

    if not path:
        _record_tool_problem(
            model,
            status="UNKNOWN",
            title=f"Executable analysis tool unavailable: {name}",
            detail=f"Optional system utility '{name}' is not installed.",
            target=target,
            tool=name,
        )
        return None

    try:
        proc = subprocess.run(
            [path, *args],
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        _record_tool_problem(
            model,
            status="UNRESOLVED",
            title=f"Executable inspection timed out: {name}",
            detail=f"{name} exceeded the {timeout:g}s analysis limit.",
            target=target,
            tool=name,
            stdout=exc.stdout or "",
            stderr=exc.stderr or "",
        )
        return None
    except OSError as exc:
        _record_tool_problem(
            model,
            status="UNKNOWN",
            title=f"Executable inspection could not start: {name}",
            detail=str(exc),
            target=target,
            tool=name,
        )
        return None

    if proc.returncode != 0:
        _record_tool_problem(
            model,
            status="UNRESOLVED",
            title=f"Executable inspection failed: {name}",
            detail=proc.stderr.strip()
            or f"{name} exited with code {proc.returncode}.",
            target=target,
            tool=name,
            stdout=proc.stdout,
            stderr=proc.stderr,
            exit_code=proc.returncode,
        )

        # Preserve partial output because some tools can emit useful
        # information before returning a non-zero status.
        if not proc.stdout:
            return None

    return proc.stdout


def _inspect_elf_symbols(
    model: AppModel,
    target: Path,
    component_id: str,
) -> dict[str, object]:
    result: dict[str, object] = {
        "tool": "nm",
        "symbol_count": 0,
        "functions_identified": 0,
    }

    output = _tool(
        model,
        "nm",
        ["-C", "--defined-only", str(target)],
        target,
    )

    if output is None:
        model.add_investigation(
            Investigation(
                new_id("U"),
                "UNRESOLVED",
                "Function identity unavailable",
                "The ELF executable could not provide usable symbol output.",
                evidence=[
                    Evidence(
                        "binary",
                        "function identity unavailable",
                        str(target),
                    )
                ],
            )
        )
        return result

    symbols = 0
    functions = 0

    for line in output.splitlines():
        parts = line.split(maxsplit=2)

        if len(parts) != 3:
            continue

        address, symbol_type, name = parts
        name = name.strip()

        if not name:
            continue

        symbols += 1

        fid = stable_id(
            "F",
            str(target),
            name,
            address,
        )

        status = "UNKNOWN"

        # nm's common text/function symbol classes.
        if symbol_type.upper() in {"T", "W"}:
            status = "RESOLVED"
            functions += 1

        model.add_function(
            Function(
                fid,
                name,
                "symbol",
                str(target),
                None,
                status,
                0.75 if status == "RESOLVED" else 0.55,
                [
                    Evidence(
                        "binary",
                        "ELF symbol",
                        str(target),
                    )
                ],
            )
        )

        model.add_relationship(
            Relationship(
                fid,
                component_id,
                "defined-in",
                "nm",
            )
        )

    result["symbol_count"] = symbols
    result["functions_identified"] = functions

    if symbols == 0:
        model.components[component_id].status = "UNRESOLVED"
        model.add_investigation(
            Investigation(
                new_id("U"),
                "UNRESOLVED",
                "Function identity unavailable",
                "The executable was inspected successfully, but no usable "
                "defined symbols were discovered.",
                evidence=[
                    Evidence(
                        "binary",
                        "zero usable symbols",
                        str(target),
                    )
                ],
            )
        )
    elif functions == 0:
        model.components[component_id].status = "UNRESOLVED"
        model.add_investigation(
            Investigation(
                new_id("U"),
                "UNRESOLVED",
                "Function identity unavailable",
                "Symbols were discovered, but none could be confidently "
                "classified as functions.",
                evidence=[
                    Evidence(
                        "binary",
                        f"{symbols} symbols discovered; 0 function symbols",
                        str(target),
                    )
                ],
            )
        )

    return result


def inspect_executable(
    model: AppModel,
    target: Path,
) -> dict[str, object]:
    target = target.resolve()
    kind = identify_target(target)

    model.target_type = kind

    component_id = stable_id(
        "C",
        str(target),
    )

    model.add_component(
        Component(
            component_id,
            target.name,
            "executable",
            str(target),
            "RESOLVED",
            [
                Evidence(
                    "binary",
                    kind,
                    str(target),
                )
            ],
        )
    )

    metadata: dict[str, object] = {
        "type": kind,
    }

    try:
        stat = target.stat()

        metadata.update(
            {
                "size": stat.st_size,
                "mode": oct(stat.st_mode),
                "executable": os.access(target, os.X_OK),
            }
        )
    except OSError as exc:
        _record_tool_problem(
            model,
            status="UNKNOWN",
            title="Executable metadata unavailable",
            detail=str(exc),
            target=target,
            tool="filesystem",
        )

    if kind == "ELF executable":
        readelf = _tool(
            model,
            "readelf",
            ["-h", "-S", "-d", str(target)],
            target,
        )

        if readelf:
            metadata["readelf"] = readelf[:20000]

        metadata["symbols"] = _inspect_elf_symbols(
            model,
            target,
            component_id,
        )

    strings = _tool(
        model,
        "strings",
        ["-n", "4", str(target)],
        target,
    )

    if strings:
        values = [
            value
            for value in strings.splitlines()
            if value.strip()
        ]

        metadata["strings_count"] = len(values)
        metadata["strings_sample"] = values[:100]

    model.metadata["executable"] = metadata

    return metadata
