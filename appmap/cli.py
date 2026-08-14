from __future__ import annotations

import argparse
import difflib
import json
import os
import shlex
import sys
from pathlib import Path

from appmap import __version__
from appmap.analyzers.code import analyze_path
from appmap.analyzers.executable import identify_target, inspect_executable
from appmap.analyzers.ui import inspect_ui
from appmap.model import AppModel
from appmap.runtime import run_target
from appmap.storage import load, read_logs, save, list_projects
from appmap.visualize import render_html, render_terminal

SOURCE_EXTENSIONS = {".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".java", ".c", ".h", ".cpp", ".cc", ".cxx", ".rs", ".go", ".rb", ".php", ".swift", ".kt", ".kts", ".sh", ".bash", ".zsh", ".lua", ".dart", ".cs"}


def _model_for(target: str, name: str | None = None) -> AppModel:
    p = Path(target).expanduser().resolve()
    project_name = name or p.stem or p.name or "application"
    return AppModel(project_name, project_name, str(p), identify_target(p))


def cmd_analyze(args: argparse.Namespace) -> int:
    model = _model_for(args.target, args.name)
    p = Path(args.target).expanduser().resolve()
    print(f"AppMap {__version__}")
    print(f"Target: {p}")
    print(f"Type:   {model.target_type}")
    if not p.exists():
        model.add_investigation(__import__("appmap.model", fromlist=["Investigation", "Evidence", "new_id"]).Investigation(
            __import__("appmap.model", fromlist=["new_id"]).new_id("U"), "UNKNOWN", "Target does not exist", str(p)
        ))
    elif p.is_dir() or p.suffix.lower() in SOURCE_EXTENSIONS:
        result = analyze_path(model, p)
        print(f"Code: {result['files']} files, {result['functions']} functions")
    if p.exists() and p.is_file() and (os.access(p, os.X_OK) or model.target_type.endswith("executable") or model.target_type in {"script", "ELF executable", "PE executable", "Mach-O executable"}):
        metadata = inspect_executable(model, p)
        print(f"Executable analysis: {metadata.get('type', model.target_type)}")
    if not args.no_ui:
        ui = inspect_ui(model)
        print(f"UI: {'available' if ui.get('available') else 'unavailable'}")
    path = save(model, args.name)
    print(f"Functions:       {len(model.functions)}")
    print(f"Relationships:   {len(model.relationships)}")
    print(f"Investigations:  {len(model.investigations)}")
    print(f"Saved: {path}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    print(render_terminal(load(args.project)))
    return 0


def cmd_functions(args: argparse.Namespace) -> int:
    model = load(args.project)
    for f in model.functions.values():
        location = f"{f.file}:{f.line}" if f.file else "-"
        print(f"{f.id:<16} {f.status:<11} {f.name:<40} {location}")
    return 0


def cmd_executions(args: argparse.Namespace) -> int:
    model = load(args.project)
    for e in model.executions.values():
        print(f"{e.id:<16} {e.status:<11} exit={str(e.exit_code):<4} {' '.join(e.command)}")
    return 0


def cmd_investigations(args: argparse.Namespace) -> int:
    model = load(args.project)
    items = list(model.investigations.values())
    if args.status:
        items = [i for i in items if i.status == args.status]
    for i in items:
        print(f"{i.id:<16} {i.status:<11} {i.title}")
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    model = load(args.project)
    if args.id in model.executions:
        print(json.dumps(model.executions[args.id].__dict__, indent=2, default=str))
        return 0
    if args.id in model.investigations:
        print(json.dumps(model.investigations[args.id].__dict__, indent=2, default=str))
        return 0
    records = [r for r in read_logs(model.name) if r.get("id") == args.id]
    if records:
        print(json.dumps(records[-1], indent=2, default=str))
        return 0
    print(f"No execution or investigation: {args.id}", file=sys.stderr)
    return 1


def cmd_logs(args: argparse.Namespace) -> int:
    records = read_logs(load(args.project).name)
    if args.status:
        records = [r for r in records if r.get("status") == args.status]
    if args.type:
        records = [r for r in records if r.get("type") == args.type]
    for record in records:
        print(json.dumps(record, sort_keys=True))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    model = load(args.project)
    execution = run_target(model, shlex.split(args.command), args.timeout, args.cwd)
    save(model, args.project)
    print(f"{execution.id}: {execution.status} exit={execution.exit_code}")
    if execution.error:
        print(f"error: {execution.error}")
    if execution.stdout:
        print("--- stdout ---")
        print(execution.stdout.rstrip())
    if execution.stderr:
        print("--- stderr ---")
        print(execution.stderr.rstrip())
    return 0 if execution.status == "RESOLVED" else 1


def cmd_visualize(args: argparse.Namespace) -> int:
    model = load(args.project)
    path = render_html(model, args.output or f"{model.name}-appmap.html")
    print(f"Visual map: {path}")
    return 0


def cmd_list(_: argparse.Namespace) -> int:
    for project in list_projects():
        print(project)
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    old = load(args.old).to_dict()
    new = load(args.new).to_dict()
    a = json.dumps(old, indent=2, sort_keys=True).splitlines()
    b = json.dumps(new, indent=2, sort_keys=True).splitlines()
    print("\n".join(difflib.unified_diff(a, b, fromfile=args.old, tofile=args.new)))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="appmap", description="Application capability, execution and debugging mapper")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("analyze", help="analyze source, executable, and available UI evidence")
    p.add_argument("target"); p.add_argument("--name"); p.add_argument("--no-ui", action="store_true"); p.set_defaults(fn=cmd_analyze)
    p = sub.add_parser("show", help="show a model in the terminal"); p.add_argument("project"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("functions", help="list discovered functions"); p.add_argument("project"); p.set_defaults(fn=cmd_functions)
    p = sub.add_parser("executions", help="list recorded executions"); p.add_argument("project"); p.set_defaults(fn=cmd_executions)
    p = sub.add_parser("investigations", help="list failures, unresolved, and unknown records"); p.add_argument("project"); p.add_argument("--status", choices=["FAILED", "UNRESOLVED", "UNKNOWN"]); p.set_defaults(fn=cmd_investigations)
    p = sub.add_parser("log", help="show one execution/investigation log"); p.add_argument("project"); p.add_argument("id"); p.set_defaults(fn=cmd_log)
    p = sub.add_parser("logs", help="show stored logs"); p.add_argument("project"); p.add_argument("--status", choices=["FAILED", "UNRESOLVED", "UNKNOWN", "RESOLVED"]); p.add_argument("--type", choices=["execution", "investigation"]); p.set_defaults(fn=cmd_logs)
    p = sub.add_parser("run", help="execute a command and record its result"); p.add_argument("project"); p.add_argument("command"); p.add_argument("--timeout", type=float, default=30); p.add_argument("--cwd"); p.set_defaults(fn=cmd_run)
    p = sub.add_parser("visualize", help="write a self-contained HTML visual map"); p.add_argument("project"); p.add_argument("--output"); p.set_defaults(fn=cmd_visualize)
    p = sub.add_parser("list", help="list saved models"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("diff", help="compare two saved models"); p.add_argument("old"); p.add_argument("new"); p.set_defaults(fn=cmd_diff)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
