from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from appmap.model import AnalysisRecord, AppModel, Evidence, new_id


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def record_analysis(
    model: AppModel,
    analyzer: str,
    target: str,
    status: str = "RESOLVED",
    detail: str = "",
) -> Iterator[dict[str, object]]:
    started = _now()

    result: dict[str, object] = {
        "status": status,
        "detail": detail,
        "evidence": [],
    }

    try:
        yield result
    except Exception as exc:
        result["status"] = "FAILED"
        result["detail"] = str(exc)
        result["evidence"] = [
            Evidence(
                "analysis",
                f"{analyzer} failed: {exc}",
                target,
            )
        ]
        raise
    finally:
        record = AnalysisRecord(
            id=new_id("A"),
            analyzer=analyzer,
            target=target,
            status=str(result["status"]),
            started=started,
            ended=_now(),
            detail=str(result["detail"]),
            evidence=list(result["evidence"]),
        )
        model.add_analysis(record)
