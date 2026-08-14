from __future__ import annotations

from pathlib import Path
import json

from appmap.model import AppModel, Evidence, Investigation, Execution

DEFAULT_DIR = Path.home() / ".appmap"


def project_dir(name: str) -> Path:
    return DEFAULT_DIR / name


def model_path(name: str) -> Path:
    return project_dir(name) / "model.json"


def logs_path(name: str) -> Path:
    return project_dir(name) / "logs.jsonl"


def save(model: AppModel, name: str | None = None) -> Path:
    project = name or model.name
    path = model_path(project)
    model.save(path)
    existing = {record.get("id") for record in read_logs(project)}
    for execution in model.executions.values():
        if execution.id not in existing:
            append_log(project, {"type": "execution", **execution.__dict__})
    existing = {record.get("id") for record in read_logs(project)}
    for investigation in model.investigations.values():
        if investigation.id not in existing:
            append_log(project, {"type": "investigation", **investigation.__dict__})
    return path


def load(name_or_path: str) -> AppModel:
    p = Path(name_or_path).expanduser()
    if not p.exists():
        p = model_path(name_or_path)
    return AppModel.load(p)


def _json_default(value):
    if hasattr(value, "__dataclass_fields__"):
        from dataclasses import asdict
        return asdict(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def append_log(model_name: str, record: dict) -> Path:
    path = logs_path(model_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, default=_json_default) + "\n")
    return path


def read_logs(model_name: str) -> list[dict]:
    path = logs_path(model_name)
    if not path.exists():
        return []
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            records.append({"status": "UNKNOWN", "detail": line})
    return records


def list_projects() -> list[str]:
    if not DEFAULT_DIR.exists():
        return []
    return sorted(
        p.name for p in DEFAULT_DIR.iterdir()
        if p.is_dir() and (p / "model.json").exists()
    )
