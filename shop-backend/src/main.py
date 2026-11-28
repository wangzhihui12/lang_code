import asyncio
import contextlib
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.v1 import auth_router
from src.api.v1 import orders as orders_router
from src.api.v1 import reviews as reviews_router
from src.api.v1 import refunds as refunds_router
from src.api.v1 import sessions as sessions_router
from src.api.v1 import products as products_router
from src.api.v1 import knowledge as knowledge_router
from src.api.v1 import knowledge_spaces as knowledge_spaces_router
from src.api.v1 import chat as chat_router
from src.utils.logger import get_logger
from src.job.embed_chunks import embedding_worker
from src.db.checkpointer import init_checkpointer,close_checkpointer
logger = get_logger(__name__)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 后台常驻向量化 worker：每 N 秒扫描一次 pending 块。
    # 模型加载与单轮执行都在 worker 内部完成，异常只记日志，不影响 web 启动。
    task = asyncio.create_task(embedding_worker())
    logger.info("Embedding worker started")
    await init_checkpointer()
    try:
        yield
    finally:
        task.cancel()
        await close_checkpointer()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        logger.info("Embedding worker stopped")

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 扁平挂载：prefix 全部写在这里，避免多层 include_router
app.include_router(auth_router, prefix="/api")
app.include_router(orders_router.router, prefix="/api")
app.include_router(reviews_router.router, prefix="/api")
app.include_router(refunds_router.router, prefix="/api")
app.include_router(sessions_router.router, prefix="/api")
app.include_router(products_router.router, prefix="/api")
app.include_router(knowledge_router.router, prefix="/api")
app.include_router(knowledge_spaces_router.router, prefix="/api")
app.include_router(chat_router.router, prefix="/api")
@app.get("/")
def read_root():
    return {"message": "Hello, World!"}



