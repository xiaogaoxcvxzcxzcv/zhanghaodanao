"""
知识图谱 API 路由

- GET /accounts/{aid}/knowledge/words → 高频词TOP50
- GET /accounts/{aid}/knowledge/co-occurrence → 词共现关系
- GET /accounts/{aid}/knowledge/blind-spots → 盲区发现
- POST /accounts/{aid}/knowledge/search → 语义搜索
- POST /accounts/{aid}/knowledge/analyze → 重建图谱
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from db import db_manager
from engines.knowledge.co_occurrence import CoOccurrenceAnalyzer
from engines.knowledge.search_engine import SearchEngine
from models.common import ok

router = APIRouter(prefix="/accounts/{account_id}/knowledge", tags=["knowledge"])


class SearchRequest(BaseModel):
    """语义搜索请求"""
    query: str = Field(min_length=1, description="搜索关键词")
    top_k: int = Field(default=20, description="返回数量上限")
    fragment_type: str | None = Field(default=None, description="碎片类型过滤")
    blogger_id: str | None = Field(default=None, description="博主ID过滤")


@router.get("/words")
async def top_words(account_id: str, limit: int = Query(default=50, ge=1, le=200)):
    """获取高频词TOP N"""
    analyzer = CoOccurrenceAnalyzer()
    return ok(analyzer.get_top_words(account_id=account_id, limit=limit))


@router.get("/co-occurrence")
async def co_occurrence(
    account_id: str,
    word: str | None = Query(default=None, description="中心词"),
    limit: int = Query(default=80, ge=1, le=300),
):
    """获取词共现图谱数据"""
    analyzer = CoOccurrenceAnalyzer()
    return ok(analyzer.get_graph(account_id=account_id, word=word, limit=limit))


@router.get("/blind-spots")
async def blind_spots(account_id: str, limit: int = Query(default=6, ge=1, le=20)):
    """发现词共现盲区"""
    analyzer = CoOccurrenceAnalyzer()
    return ok(analyzer.find_blind_spots(account_id=account_id, top_k=limit))


@router.post("/search")
async def search_fragments(account_id: str, payload: SearchRequest):
    """语义搜索碎片"""
    engine = SearchEngine()
    return ok(engine.search(
        account_id=account_id,
        query=payload.query,
        top_k=payload.top_k,
        fragment_type=payload.fragment_type,
        blogger_id=payload.blogger_id,
    ))


@router.post("/analyze")
async def analyze(account_id: str):
    """重建词共现图谱"""
    brain = db_manager.get_brain_db(account_id)
    brain.rebuild_word_graph()
    return ok({"success": True, "word_count": len(brain.top_words(200))})
