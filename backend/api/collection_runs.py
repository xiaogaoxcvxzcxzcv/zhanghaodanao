from fastapi import APIRouter, BackgroundTasks, HTTPException

from db import db_manager
from models.common import ok
from services.real_collect_pipeline import RealCollectPipeline

router = APIRouter(prefix="/accounts/{account_id}", tags=["collection-runs"])


@router.get("/collection-runs/{run_id}")
async def get_collection_run(account_id: str, run_id: str):
    run = db_manager.get_brain_db(account_id).get_collection_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Collection run not found")
    return ok(run)


@router.get("/collection-runs/{run_id}/items")
async def list_collection_run_items(account_id: str, run_id: str):
    return ok(db_manager.get_brain_db(account_id).list_collection_run_items(run_id))


@router.post("/collection-runs/{run_id}/retry-failed")
async def retry_failed_items(account_id: str, run_id: str, background_tasks: BackgroundTasks):
    run = db_manager.get_brain_db(account_id).get_collection_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Collection run not found")
    background_tasks.add_task(RealCollectPipeline().run, account_id, run_id, run["input_url"])
    return ok({"run_id": run_id, "status": "queued"})


@router.get("/articles/{article_id}/comments")
async def list_article_comments(account_id: str, article_id: str):
    return ok(db_manager.get_brain_db(account_id).list_comments(article_id))


@router.get("/bloggers/{blogger_id}/comment-terms")
async def list_blogger_comment_terms(account_id: str, blogger_id: str):
    return ok(db_manager.get_brain_db(account_id).list_comment_terms(blogger_id=blogger_id, article_id=None))


@router.get("/articles/{article_id}/comment-terms")
async def list_article_comment_terms(account_id: str, article_id: str):
    brain = db_manager.get_brain_db(account_id)
    article = brain.get_article(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return ok(brain.list_comment_terms(blogger_id=article["blogger_id"], article_id=article_id))
