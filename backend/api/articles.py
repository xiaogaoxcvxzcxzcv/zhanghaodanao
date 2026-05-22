from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from db import db_manager
from models.common import ok

router = APIRouter(prefix="/accounts/{account_id}", tags=["articles"])


class ArticleFilterRequest(BaseModel):
    is_filtered: bool
    reason: str = ""


class FilterRule(BaseModel):
    field: str
    operator: str
    value: int


class BatchFilterRequest(BaseModel):
    rules: list[FilterRule]


@router.get("/bloggers/{blogger_id}/articles")
async def list_blogger_articles(
    account_id: str,
    blogger_id: str,
    status: str = "all",
    page: int = 1,
    size: int = 20,
):
    """列出博主的文章/视频列表，支持按状态筛选和分页

    status 参数：all(全部)、qualified(合格)、filtered(被过滤)、burst(爆款)、extracted(已拆解)
    """
    return ok(
        db_manager.get_brain_db(account_id).list_articles_paged(
            blogger_id=blogger_id,
            status=status,
            page=page,
            size=size,
        )
    )


@router.get("/articles/{article_id}")
async def get_article(account_id: str, article_id: str):
    """获取单篇文章/视频详情"""
    article = db_manager.get_brain_db(account_id).get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return ok(article)


@router.post("/bloggers/{blogger_id}/articles/filter")
async def batch_filter_articles(account_id: str, blogger_id: str, payload: BatchFilterRequest):
    """批量筛选文章：按规则筛选，is_filtered=True 的标记灰色，is_burst=True 的标记爆款

    筛选规则示例：
    - field=like_count, operator=lt, value=1000 → 点赞低于1000的标记为被过滤
    - field=comment_count, operator=lt, value=50 → 评论低于50的标记为被过滤
    """
    if not db_manager.get_brain_db(account_id).get_blogger(blogger_id):
        raise HTTPException(status_code=404, detail="博主不存在")
    result = db_manager.get_brain_db(account_id).batch_filter_articles(
        blogger_id,
        [item.model_dump() for item in payload.rules],
    )
    return ok(result)


@router.put("/articles/{article_id}/filter")
async def update_article_filter(account_id: str, article_id: str, payload: ArticleFilterRequest):
    """更新单篇文章的筛选状态"""
    article = db_manager.get_brain_db(account_id).update_article_filter(
        article_id,
        payload.is_filtered,
        payload.reason,
    )
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")
    return ok(article)
