from fastapi import APIRouter
from pydantic import BaseModel

from db import db_manager
from models.common import ok

router = APIRouter(prefix="/accounts/{account_id}", tags=["fragments"])


class FragmentSearchRequest(BaseModel):
    query: str = ""
    top_k: int = 20
    fragment_type: str | None = None
    blogger_id: str | None = None


@router.get("/fragments")
async def list_fragments(
    account_id: str,
    blogger_id: str | None = None,
    fragment_type: str | None = None,
    page: int = 1,
    size: int = 80,
):
    """碎片列表：支持按博主ID、碎片类型筛选和分页

    fragment_type 可选值：
    hook(钩子) / golden_quote(金句) / pain_point(痛点) /
    associated_word(关联词) / high_freq_word(高频词) /
    emotion_trigger(情绪触发) / closing_hook(结尾钩子) /
    conflict_pattern(冲突模式) / viewpoint(观点) /
    essence_summary(精华摘要)
    """
    return ok(
        db_manager.get_brain_db(account_id).list_fragments_paged(
            blogger_id=blogger_id,
            fragment_type=fragment_type,
            page=page,
            size=size,
        )
    )


@router.post("/fragments/search")
async def search_fragments(account_id: str, payload: FragmentSearchRequest):
    """语义搜索碎片（当前用关键词搜索，后续接SeekDB向量搜索）

    根据查询关键词匹配碎片内容和来源标题
    """
    return ok(
        db_manager.get_brain_db(account_id).search_fragments(
            payload.query,
            top_k=payload.top_k,
            fragment_type=payload.fragment_type,
        )
    )


@router.post("/fragments/hybrid-search")
async def hybrid_search_fragments(account_id: str, payload: FragmentSearchRequest):
    """混合搜索碎片：结合精确匹配、关键词匹配和类型权重"""
    return ok(
        db_manager.get_brain_db(account_id).hybrid_search_fragments(
            payload.query,
            top_k=payload.top_k,
            fragment_type=payload.fragment_type,
            blogger_id=payload.blogger_id,
        )
    )


@router.get("/articles/{article_id}/fragments")
async def get_article_fragments(account_id: str, article_id: str):
    """获取某视频/文章的所有碎片"""
    return ok(db_manager.get_brain_db(account_id).get_article_fragments(article_id))
