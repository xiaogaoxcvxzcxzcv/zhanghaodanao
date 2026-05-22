"""Append-only browser task logs."""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config import DATA_DIR

BASE_DIR = Path(os.getenv("ZHANGHAODANAO_HOME") or (DATA_DIR / "browser_env"))
BROWSER_LOGS_DIR = BASE_DIR / "browser_logs"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _log_path(job_id: str) -> Path:
    BROWSER_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return BROWSER_LOGS_DIR / f"{job_id}.jsonl"


def append_job_log(job_id: str, message: str, level: str = "info", data: Optional[dict] = None) -> dict:
    row = {
        "at": _now(),
        "level": level,
        "message": message,
        "data": data or {},
    }
    path = _log_path(job_id)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def read_job_logs(job_id: str, limit: int = 200) -> list[dict]:
    path = _log_path(job_id)
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines()[-max(1, min(limit, 1000)):]:
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    return rows
