"""
文章/视频 Pydantic 数据模型
"""
from pydantic import BaseModel, Field


class ArticleResponse(BaseModel):
    """文章响应"""
    id: str = ""
    blogger_id: str = ""
    title: str = ""
    content: str = ""
    source_url: str = ""
    cover_url: str = ""
    duration_sec: int = 0
    like_count: int = 0
    comment_count: int = 0
    favorite_count: int = 0
    share_count: int = 0
    is_filtered: bool = False
    filter_reason: str = ""
    is_burst: bool = False
    is_extracted: bool = False
    created_at: str = ""
    updated_at: str = ""


class FilterRule(BaseModel):
    """单条筛选规则"""
    field: str = Field(description="筛选字段：like_count | comment_count | favorite_count | share_count | duration_sec")
    operator: str = Field(description="操作符：gt | lt | gte | lte | eq | neq")
    value: int = Field(description="阈值")


class FilterRequest(BaseModel):
    """批量筛选请求"""
    rules: list[FilterRule] = Field(default_factory=list, description="筛选规则列表")


class ArticleFilterRequest(BaseModel):
    """更新单篇文章筛选状态"""
    is_filtered: bool
    reason: str = ""
