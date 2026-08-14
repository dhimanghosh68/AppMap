from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import hashlib
import json
import uuid

STATUSES = ("RESOLVED", "FAILED", "UNRESOLVED", "UNKNOWN")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def stable_id(prefix: str, *parts: object) -> str:
    raw = "\0".join(str(p) for p in parts).encode("utf-8", "replace")
    return f"{prefix}{hashlib.sha1(raw).hexdigest()[:12]}"


def new_id(prefix: str) -> str:
    return f"{prefix}{uuid.uuid4().hex[:12]}"


@dataclass
class Evidence:
    kind: str
    detail: str
    source: str = ""
    timestamp: str = field(default_factory=now_iso)


@dataclass
class Component:
    id: str
    name: str
    kind: str
    path: str = ""
    status: str = "UNKNOWN"
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class Function:
    id: str
    name: str
    kind: str = "function"
    file: str = ""
    line: int | None = None
    status: str = "UNKNOWN"
    confidence: float = 0.0
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class Interface:
    id: str
    name: str
    kind: str
    target: str = ""
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class State:
    id: str
    name: str
    kind: str = "state"
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class Relationship:
    source: str
    target: str
    kind: str
    evidence: str = ""


@dataclass
class Execution:
    id: str
    target: str
    command: list[str]
    status: str
    started: str
    ended: str
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    error: str = ""
    function_id: str = ""
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class Investigation:
    id: str
    status: str
    title: str
    detail: str
    created: str = field(default_factory=now_iso)
    evidence: list[Evidence] = field(default_factory=list)


@dataclass
class AppModel:
    id: str
    name: str
    target: str
    target_type: str
    created: str = field(default_factory=now_iso)
    updated: str = field(default_factory=now_iso)
    components: dict[str, Component] = field(default_factory=dict)
    functions: dict[str, Function] = field(default_factory=dict)
    interfaces: dict[str, Interface] = field(default_factory=dict)
    states: dict[str, State] = field(default_factory=dict)
    relationships: list[Relationship] = field(default_factory=list)
    executions: dict[str, Execution] = field(default_factory=dict)
    investigations: dict[str, Investigation] = field(default_factory=dict)
    workflows: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def touch(self) -> None:
        self.updated = now_iso()

    def add_component(self, value: Component) -> None:
        self.components[value.id] = value
        self.touch()

    def add_function(self, value: Function) -> None:
        self.functions[value.id] = value
        self.touch()

    def add_interface(self, value: Interface) -> None:
        self.interfaces[value.id] = value
        self.touch()

    def add_state(self, value: State) -> None:
        self.states[value.id] = value
        self.touch()

    def add_relationship(self, value: Relationship) -> None:
        if value not in self.relationships:
            self.relationships.append(value)
            self.touch()

    def add_execution(self, value: Execution) -> None:
        self.executions[value.id] = value
        self.touch()

    def add_investigation(self, value: Investigation) -> None:
        self.investigations[value.id] = value
        self.touch()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AppModel":
        data = dict(data)
        data["components"] = {
            k: Component(**v) for k, v in data.get("components", {}).items()
        }
        for item in data["components"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        data["functions"] = {k: Function(**v) for k, v in data.get("functions", {}).items()}
        for item in data["functions"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        data["interfaces"] = {k: Interface(**v) for k, v in data.get("interfaces", {}).items()}
        for item in data["interfaces"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        data["states"] = {k: State(**v) for k, v in data.get("states", {}).items()}
        for item in data["states"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        data["relationships"] = [Relationship(**r) for r in data.get("relationships", [])]
        data["executions"] = {k: Execution(**v) for k, v in data.get("executions", {}).items()}
        for item in data["executions"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        data["investigations"] = {
            k: Investigation(**v) for k, v in data.get("investigations", {}).items()
        }
        for item in data["investigations"].values():
            item.evidence = [Evidence(**e) for e in item.evidence]
        return cls(**data)

    def save(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "AppModel":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
