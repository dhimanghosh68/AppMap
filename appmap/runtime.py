from __future__ import annotations

import os
import signal
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from appmap.model import AppModel, Evidence, Execution, Investigation, new_id
from appmap.storage import append_log


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _record(model: AppModel, execution: Execution) -> None:
    model.add_execution(execution)
    append_log(model.name, {"type": "execution", **execution.__dict__})


def _investigate(model: AppModel, status: str, title: str, detail: str, evidence: list[Evidence]) -> Investigation:
    item = Investigation(new_id("U"), status, title, detail, evidence=evidence)
    model.add_investigation(item)
    append_log(model.name, {"type": "investigation", **item.__dict__})
    return item


def run_target(
    model: AppModel,
    command: list[str],
    timeout: float = 30.0,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
) -> Execution:
    if not command:
        raise ValueError("command must not be empty")
    started = _now()
    eid = new_id("E")
    try:
        proc = subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
            exit_code = proc.returncode
            status = "RESOLVED" if exit_code == 0 else "FAILED"
            error = "" if status == "RESOLVED" else (stderr.strip() or f"process exited with code {exit_code}")
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                stdout, stderr = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                stdout, stderr = proc.communicate()
            exit_code = proc.returncode
            status = "FAILED"
            error = f"execution timed out after {timeout}s"
            stderr = (stderr or "") + f"\nAppMap: {error}"
        execution = Execution(
            eid, command[0], command, status, started, _now(), exit_code,
            stdout or "", stderr or "", error,
            evidence=[Evidence("runtime", "process execution captured", command[0])],
        )
        _record(model, execution)
        if status == "FAILED":
            _investigate(
                model, "FAILED", f"Execution failed: {' '.join(command)}", error,
                [Evidence("execution", eid, command[0])],
            )
        return execution
    except FileNotFoundError as exc:
        execution = Execution(
            eid, command[0], command, "FAILED", started, _now(), None, "", "", str(exc),
            evidence=[Evidence("runtime", "executable not found", command[0])],
        )
        _record(model, execution)
        _investigate(model, "FAILED", f"Executable not found: {command[0]}", str(exc), [Evidence("execution", eid, command[0])])
        return execution
    except PermissionError as exc:
        execution = Execution(
            eid, command[0], command, "FAILED", started, _now(), None, "", "", str(exc),
            evidence=[Evidence("runtime", "permission denied", command[0])],
        )
        _record(model, execution)
        _investigate(model, "FAILED", f"Permission denied: {command[0]}", str(exc), [Evidence("execution", eid, command[0])])
        return execution
    except Exception as exc:
        execution = Execution(
            eid, command[0], command, "UNKNOWN", started, _now(), None, "", "", str(exc),
            evidence=[Evidence("runtime", "execution could not be classified", command[0])],
        )
        _record(model, execution)
        _investigate(model, "UNKNOWN", f"Execution could not be classified: {command[0]}", str(exc), [Evidence("execution", eid, command[0])])
        return execution
