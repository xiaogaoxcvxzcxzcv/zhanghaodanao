"""File-based account locks for serial browser tasks."""

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from config import DATA_DIR

BASE_DIR = Path(os.getenv("ZHANGHAODANAO_HOME") or (DATA_DIR / "browser_env"))
BROWSER_LOCKS_DIR = BASE_DIR / "browser_locks"
DEFAULT_LOCK_TTL_SECONDS = 15 * 60


def _now_dt() -> datetime:
    return datetime.now(timezone.utc)


def _now() -> str:
    return _now_dt().isoformat()


def _lock_path(account_id: str) -> Path:
    BROWSER_LOCKS_DIR.mkdir(parents=True, exist_ok=True)
    return BROWSER_LOCKS_DIR / f"{account_id}.json"


def _read_lock(account_id: str) -> Optional[dict]:
    path = _lock_path(account_id)
    if not path.exists():
        return None
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    expires_at = lock.get("expires_at")
    if expires_at:
        try:
            if datetime.fromisoformat(expires_at) <= _now_dt():
                path.unlink(missing_ok=True)
                return None
        except Exception:
            path.unlink(missing_ok=True)
            return None
    return lock


def get_account_lock(account_id: str) -> Optional[dict]:
    return _read_lock(account_id)


def acquire_account_lock(account_id: str, job_id: str, ttl_seconds: int = DEFAULT_LOCK_TTL_SECONDS) -> tuple[bool, Optional[dict]]:
    current = _read_lock(account_id)
    if current and current.get("locked_by") != job_id:
        return False, current
    lock = {
        "account_id": account_id,
        "locked": True,
        "locked_by": job_id,
        "locked_at": _now(),
        "expires_at": (_now_dt() + timedelta(seconds=ttl_seconds)).isoformat(),
    }
    _lock_path(account_id).write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    return True, lock


def release_account_lock(account_id: str, job_id: Optional[str] = None) -> bool:
    current = _read_lock(account_id)
    if not current:
        return True
    if job_id and current.get("locked_by") != job_id:
        return False
    _lock_path(account_id).unlink(missing_ok=True)
    return True
