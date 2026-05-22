"""
技能包数据模型

用于API请求/响应的类型定义
"""
from pydantic import BaseModel, Field


class SkillPackCreate(BaseModel):
    """创建技能包请求"""
    blogger_id: str = Field(description="博主ID")
    template_type: str = Field(default="deep", description="模板类型：deep/quick/title/story/evolution")
    model: str | None = Field(default=None, description="DeepSeek模型名称")


class SkillPackUpdate(BaseModel):
    """更新技能包请求"""
    name: str | None = Field(default=None, description="技能包名称")
    summary: str | None = Field(default=None, description="摘要")
    format_prompt: str | None = Field(default=None, description="格式提示词")
    style_dimensions: dict | None = Field(default=None, description="文风维度")
    story_core: dict | None = Field(default=None, description="故事核")
    writing_rules: list[str] | None = Field(default=None, description="创作规则")
    title_patterns: list[str] | None = Field(default=None, description="标题模板")


class SkillPackResponse(BaseModel):
    """技能包响应"""
    id: str
    blogger_id: str
    name: str
    template_type: str
    summary: str = ""
    style_dimensions: dict = {}
    story_core: dict = {}
    title_patterns: list[str] = []
    writing_rules: list[str] = []
    format_prompt: str = ""
    source_article_ids: list[str] = []
    created_at: str = ""
    updated_at: str = ""
