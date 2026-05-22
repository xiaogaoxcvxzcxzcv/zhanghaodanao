"""
账号智慧大脑 — FastAPI 入口

端口：18082
API前缀：/api/v1
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.accounts import router as accounts_router
from api.articles import router as articles_router
from api.bloggers import router as bloggers_router
from api.collection_runs import router as collection_runs_router
from api.creation import router as creation_router
from api.fragments import router as fragments_router
from api.knowledge import router as knowledge_router
from api.monitor import router as monitors_router
from api.settings import router as settings_router
from api.skillpacks import router as skillpacks_router
from api.tasks import router as tasks_router
from config import HOST, PORT
from db import db_manager
from models.common import ok


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期：启动时初始化DB，关闭时释放资源"""
    db_manager.init()
    yield
    db_manager.close()


app = FastAPI(title="账号智慧大脑", version="0.1.0", lifespan=lifespan)

# CORS 中间件 — 允许前端开发服务器和 Tauri WebView 访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "tauri://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health")
async def health():
    """健康检查接口"""
    return ok({"status": "ok", "service": "zhanghaodanao-api"})


# 注册所有路由
app.include_router(accounts_router, prefix="/api/v1")
app.include_router(bloggers_router, prefix="/api/v1")
app.include_router(collection_runs_router, prefix="/api/v1")
app.include_router(articles_router, prefix="/api/v1")
app.include_router(fragments_router, prefix="/api/v1")
app.include_router(skillpacks_router, prefix="/api/v1")
app.include_router(creation_router, prefix="/api/v1")
app.include_router(knowledge_router, prefix="/api/v1")
app.include_router(tasks_router, prefix="/api/v1")
app.include_router(settings_router, prefix="/api/v1")
app.include_router(monitors_router, prefix="/api/v1")


if __name__ == "__main__":
    uvicorn.run("main:app", host=HOST, port=PORT, reload=False)
