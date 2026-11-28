"""知识库 schema 自检 / 自动修复（应用启动时调用，幂等）。

修复两类历史遗留不一致：

1) knowledge_chunks.embedding_status 的 CHECK 约束可能是旧版（不含 done，或只允许 embedded），
   导致向量化写状态时报 CheckViolationError。这里统一为兼容集合（含 done 与 embedded）。

2) knowledge_embeddings 可能是旧 ORM 建的（id bigint、列名 dimensions、vector(1536)），
   与当前模型/维度不一致，必要时重建为 vector(EMBEDDING_DIM)。

两个修复各自独立事务，互不影响；任一失败只记日志，不影响服务启动。
"""

from sqlalchemy import text

from src.db.pg_db import engine
from src.models.knowledge import EMBEDDING_DIM
from src.utils.logger import get_logger

logger = get_logger(__name__)

_STATUS_VALUES = "('pending', 'processing', 'done', 'embedded', 'failed')"


async def ensure_embeddings_schema() -> None:
    await _fix_chunk_status_constraint()
    await _ensure_embeddings_table()
    await _ensure_search_vector_column()


async def _fix_chunk_status_constraint() -> None:
    """把 embedding_status 的 CHECK 约束统一成兼容 done / embedded 的集合。"""
    try:
        async with engine.begin() as conn:
            exists = await conn.scalar(text("SELECT to_regclass('public.knowledge_chunks')"))
            if exists is None:
                return
            await conn.execute(
                text(
                    "ALTER TABLE knowledge_chunks "
                    "DROP CONSTRAINT IF EXISTS knowledge_chunks_embedding_status_check"
                )
            )
            await conn.execute(
                text(
                    "ALTER TABLE knowledge_chunks "
                    "ADD CONSTRAINT knowledge_chunks_embedding_status_check "
                    f"CHECK (embedding_status IN {_STATUS_VALUES})"
                )
            )
        logger.info("knowledge_chunks.embedding_status 约束已统一 %s", _STATUS_VALUES)
    except Exception as e:  # noqa: BLE001
        logger.warning("统一 embedding_status 约束失败：%s", e)


async def _ensure_embeddings_table() -> None:
    """校验 knowledge_embeddings 结构，必要时重建为 vector(EMBEDDING_DIM)。"""
    dim = EMBEDDING_DIM
    try:
        async with engine.begin() as conn:
            chunks = await conn.scalar(text("SELECT to_regclass('public.knowledge_chunks')"))
            if chunks is None:
                logger.warning("knowledge_chunks 不存在，跳过 embedding 表校验")
                return

            emb = await conn.scalar(text("SELECT to_regclass('public.knowledge_embeddings')"))
            if emb is not None:
                emb_type = await conn.scalar(
                    text(
                        "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                        "WHERE attrelid='knowledge_embeddings'::regclass AND attname='embedding'"
                    )
                )
                has_dim = await conn.scalar(
                    text(
                        "SELECT 1 FROM information_schema.columns "
                        "WHERE table_name='knowledge_embeddings' AND column_name='dim'"
                    )
                )
                id_is_varchar = await conn.scalar(
                    text(
                        "SELECT 1 FROM information_schema.columns "
                        "WHERE table_name='knowledge_embeddings' AND column_name='id' "
                        "AND data_type='character varying'"
                    )
                )
                if emb_type == f"vector({dim})" and has_dim and id_is_varchar:
                    logger.info("knowledge_embeddings 结构正确 (vector(%d))", dim)
                    return

            logger.warning("重建 knowledge_embeddings -> vector(%d)", dim)
            await conn.execute(text("DROP TABLE IF EXISTS knowledge_embeddings"))
            await conn.execute(
                text(
                    f"""
                    CREATE TABLE knowledge_embeddings (
                        id         VARCHAR(64) PRIMARY KEY,
                        chunk_id   VARCHAR(64) NOT NULL REFERENCES knowledge_chunks(id) ON DELETE CASCADE,
                        model      VARCHAR(64) NOT NULL DEFAULT 'bge-m3',
                        dim        INTEGER NOT NULL DEFAULT {dim},
                        embedding  vector({dim}) NOT NULL,
                        search_vector tsvector,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        CONSTRAINT uq_knowledge_embedding_chunk_model UNIQUE (chunk_id, model)
                    )
                    """
                )
            )
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_hnsw "
                    "ON knowledge_embeddings USING hnsw (embedding vector_cosine_ops)"
                )
            )
            logger.info("knowledge_embeddings 重建完成 (vector(%d))", dim)
    except Exception as e:  # noqa: BLE001
        logger.error("embedding 表校验/重建失败：%s", e)


async def _ensure_search_vector_column() -> None:
    """确保 search_vector(tsvector) 列与 GIN 索引存在（幂等）。"""
    try:
        async with engine.begin() as conn:
            exists = await conn.scalar(
                text("SELECT to_regclass('public.knowledge_embeddings')")
            )
            if exists is None:
                return
            await conn.execute(
                text(
                    "ALTER TABLE knowledge_embeddings "
                    "ADD COLUMN IF NOT EXISTS search_vector tsvector"
                )
            )
            await conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_search_vector "
                    "ON knowledge_embeddings USING gin (search_vector)"
                )
            )
        logger.info("knowledge_embeddings.search_vector 列与 GIN 索引已就绪")
    except Exception as e:  # noqa: BLE001
        logger.warning("准备 search_vector 列失败：%s", e)
