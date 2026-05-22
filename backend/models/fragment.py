"""
碎片 Pydantic 数据模型
"""
from pydantic import BaseModel, Field


class FragmentResponse(BaseModel):
    """碎片响应"""
    id: str = ""
    article_id: str = ""
    blogger_id: str = ""
    fragment_type: str = ""
    type_label: str = ""
    content: str = ""
    source_title: str = ""
    tags: list[str] = Field(default_factory=list)
    score: float = 0.0
    created_at: str = ""


class FragmentSearchRequest(BaseModel):
    """碎片搜索请求"""
    query: str = Field(default="", max_length=200, description="搜索关键词")
    top_k: int = Field(default=20, ge=1, le=100, description="返回条数上限")
    fragment_type: str | None = Field(default=None, description="碎片类型过滤")
    blogger_id: str | None = Field(default=None, description="按博主过滤")
