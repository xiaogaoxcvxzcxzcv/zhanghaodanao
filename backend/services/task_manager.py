from datetime import datetime, timezone
from threading import Lock
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class TaskManager:
    def __init__(self) -> None:
        self._tasks: dict[str, dict] = {}
        self._lock = Lock()

    def create(self, kind: str, message: str) -> dict:
        task_id = str(uuid4())
        task = {
            "task_id": task_id,
            "kind": kind,
            "status": "pending",
            "stage": "pending",
            "progress": 0,
            "message": message,
            "result": None,
            "error": "",
            "created_at": utc_now(),
            "updated_at": utc_now(),
        }
        with self._lock:
            self._tasks[task_id] = task
        return task.copy()

    def get(self, task_id: str) -> dict | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return task.copy() if task else None

    def update(self, task_id: str, status: str, stage: str, progress: int, message: str) -> dict | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task.update(
                {
                    "status": status,
                    "stage": stage,
                    "progress": max(0, min(100, progress)),
                    "message": message,
                    "updated_at": utc_now(),
                }
            )
            return task.copy()

    def done(self, task_id: str, result: dict | None = None, message: str = "完成") -> dict | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task.update(
                {
                    "status": "done",
                    "stage": "done",
                    "progress": 100,
                    "message": message,
                    "result": result,
                    "updated_at": utc_now(),
                }
            )
            return task.copy()

    def fail(self, task_id: str, error: str) -> dict | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task.update(
                {
                    "status": "failed",
                    "stage": "failed",
                    "progress": 100,
                    "message": error,
                    "error": error,
                    "updated_at": utc_now(),
                }
            )
            return task.copy()


task_manager = TaskManager()
