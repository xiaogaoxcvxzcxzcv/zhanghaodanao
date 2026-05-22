"""
博主 Pydantic 数据模型
"""
from pydantic import BaseModel, Field


class BloggerCreate(BaseModel):
    """创建博主请求"""
    name: str = Field(default="", max_length=100, description="博主昵称")
    url: str = Field(default="", max_length=500, description="主页链接")
    platform: str = Field(default="douyin", description="平台：douyin | wechat")


class BloggerUpdate(BaseModel):
    """更新博主请求"""
    name: str | None = Field(default=None, max_length=100)
    enabled: bool | None = Field(default=None, description="是否启用为 AI 员工")


class BloggerResponse(BaseModel):
    """博主响应"""
    id: str = ""
    name: str = ""
    platform: str = "douyin"
    profile_url: str = ""
    avatar_url: str = ""
    follower_count: int = 0
    video_count: int = 0
    fragment_count: int = 0
    skillpack_count: int = 0
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""
