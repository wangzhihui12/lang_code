"""知识块批量向量化任务（BGE-M3）。

作为后台协程，由 main.py 的 lifespan 启动：
- embedding_worker() 常驻循环：预加载模型，然后每隔 interval 秒扫描一次 pending 块；
- run() 单轮处理：分批拉取 pending → 向量化 → 落库，跑完即返回成功条数。

也可单独调试单轮：
    import asyncio
    from src.job.embed_chunks import run
    asyncio.run(run(limit=10, batch_size=8))
"""

import asyncio

from src.config.setting import get_settings
from src.core.embedding_manager import (
    embed_documents,
    get_embedding_dimension,
    initialize_embeddings,
)
from src.db.pg_db import async_session
from src.services.knowledge_service import KnowledgeService
from src.utils.logger import get_logger

logger = get_logger(__name__)


async def run(limit: int = 0, batch_size: int | None = None) -> int:
    """单轮处理 pending 块，返回本轮成功向量化的数量。

    :param limit: 最多处理多少个块（0 = 处理完所有 pending）
    :param batch_size: 每批向量化数量（None 则取配置 embedding_batch_size）
    """
    settings = get_settings()
    batch_size = batch_size or settings.embedding_batch_size

    processed = 0
    async with async_session() as db:
        service = KnowledgeService(db)
        while True:
#             情况一：limit == 0（不限制总量）

# not limit 为真 → take = batch_size。每轮固定取一整批，一直循环到 pending 取空为止。

# 情况二：limit > 0（有总量上限）

# take = min(batch_size, limit - processed)：

# limit - processed = 还剩多少额度；
# min(...) = 既不超过每批大小 batch_size，也不超过剩余额度。
            take = batch_size if not limit else min(batch_size, limit - processed)
            if take <= 0:
                break

            pending = await service.list_pending_chunks(limit=take)
            if not pending:
                break

            texts = [c.content for c in pending]
            try:
                vectors = await embed_documents(texts)
            except Exception as exc:  # noqa: BLE001
                logger.error("向量化失败（整批）：%s", exc)
                for c in pending:
                    await service.mark_chunk_failed(c.id, str(exc))
                processed += len(pending)
                continue

            for chunk, vector in zip(pending, vectors, strict=True):
                try:
                    await service.save_embedding(chunk.id, vector)
                    processed += 1
                except Exception as exc:  # noqa: BLE001
                    logger.error("写入失败 chunk=%s: %s", chunk.id, exc)
                    await service.mark_chunk_failed(chunk.id, str(exc))

            logger.info("已处理 %d 个 chunk...", processed)

    return processed


async def embedding_worker(interval_seconds: int | None = None) -> None:
    """常驻定时 worker：预加载模型 + 周期性扫描待向量化块。

    - 模型加载与单轮执行都在这里完成，异常只记录日志、不抛出，
      因此不会影响 web 服务启动或其它接口。
    - 未安装本地 embedding 依赖时，每轮 run 会因懒加载失败被捕获并记录，
      服务仍可正常对外提供其它功能。
    """
    settings = get_settings()
    interval = interval_seconds or settings.embedding_job_interval_seconds

    logger.info(
        "Embedding worker 启动：model=%s device=%s dim=%d interval=%ds",
        settings.embedding_model,
        settings.embedding_device,
        get_embedding_dimension(),
        interval,
    )

    try:
        await initialize_embeddings()
        logger.info("Embedding 模型加载完成")
    except Exception as exc:  # noqa: BLE001
        logger.error("Embedding 模型预加载失败，将在执行时重试：%s", exc)

    while True:
        try:
            count = await run(0, settings.embedding_batch_size)
            if count:
                logger.info("本轮向量化完成：%d 个", count)
        except Exception as exc:  # noqa: BLE001
            logger.error("embedding job 单轮执行异常：%s", exc)
        await asyncio.sleep(interval)
