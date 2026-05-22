"""
账号相关 Pydantic 模型
"""
from typing import Literal

from pydantic import BaseModel, Field

Platform = Literal["douyin", "wechat"]


class AccountCreate(BaseModel):
    """创建账号请求"""
    name: str = Field(min_length=1, max_length=80)
    platform: Platform
    description: str | None = Field(default=None, max_length=300)


class AccountUpdate(BaseModel):
    """更新账号请求"""
    name: str | None = Field(default=None, min_length=1, max_length=80)
    platform: Platform | None = None
    description: str | None = Field(default=None, max_length=300)
    avatar: str | None = None
    settings: dict | None = None


class AccountResponse(BaseModel):
    """账号响应"""
    id: str
    name: str
    platform: Platform
    description: str = ""
    avatar: str = ""
    db_path: str
    settings: dict = Field(default_factory=dict)
    ai_worker_count: int = 0
    fragment_count: int = 0
    created_at: str
    updated_at: str
