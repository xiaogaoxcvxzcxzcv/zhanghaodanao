"""
知识图谱数据模型

用于API响应的类型定义
"""
from pydantic import BaseModel, Field


class WordNodeResponse(BaseModel):
    """词频节点响应"""
    word: str = Field(description="词语")
    frequency: int = Field(default=0, description="出现频率")
    weight: float = Field(default=0.0, description="权重")


class CoOccurrenceEdgeResponse(BaseModel):
    """词共现边响应"""
    id: str = Field(description="记录ID")
    word_a: str = Field(description="词A")
    word_b: str = Field(description="词B")
    count: int = Field(default=0, description="共现次数")
    strength: float = Field(default=0.0, description="共现强度")


class CoOccurrenceGraphResponse(BaseModel):
    """词共现图谱响应"""
    nodes: list[WordNodeResponse] = Field(default_factory=list, description="节点列表")
    edges: list[CoOccurrenceEdgeResponse] = Field(default_factory=list, description="边列表")
    center_word: str | None = Field(default=None, description="中心词（如有）")


class BlindSpotResponse(BaseModel):
    """盲区发现响应"""
    word_a: str = Field(description="词A")
    word_b: str = Field(description="词B")
    gap_score: float = Field(default=0.0, description="空缺分数")
    suggestion: str = Field(default="", description="建议")
