"""
通用响应模型
"""
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel):
    """API 统一响应格式"""
    code: int = 0
    data: Any = None
    message: str = "ok"


class PagedResponse(BaseModel):
    """分页响应"""
    items: list = Field(default_factory=list)
    total: int = 0
    page: int = 1
    pageSize: int = 20


class TaskProgress(BaseModel):
    """异步任务进度"""
    taskId: str = ""
    status: str = "pending"  # pending / running / done / error
    progress: int = 0        # 0~100
    message: str = ""


def ok(data: Any = None, message: str = "ok") -> dict:
    """成功响应快捷方法"""
    return {"code": 0, "data": data, "message": message}


def fail(message: str, code: int = -1) -> dict:
    """失败响应快捷方法"""
    return {"code": code, "data": None, "message": message}
