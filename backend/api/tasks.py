from fastapi import APIRouter, HTTPException

from models.common import ok
from services.task_manager import task_manager

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}")
async def get_task(task_id: str):
    task = task_manager.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return ok(task)
