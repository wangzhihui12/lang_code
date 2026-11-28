"""重建 knowledge_embeddings 表为 BGE-M3 的 vector(1024)。

背景：早期表可能是由 ORM create_all 建的（id bigint、列名 dimensions、无 updated_at），
与当前模型/维度不一致。本脚本可重复执行：直接重建表（向量可重算，重建无数据风险）。

用法（在 shop-backend 目录下执行）：
    ./.venv/bin/python scripts/migrate_embeddings.py
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text  # noqa: E402

from src.db.pg_db import engine  # noqa: E402

DDL = [
    "DROP TABLE IF EXISTS knowledge_embeddings",
    """
    CREATE TABLE knowledge_embeddings (
        id         VARCHAR(64) PRIMARY KEY,
        chunk_id   VARCHAR(64) NOT NULL REFERENCES knowledge_chunks(id) ON DELETE CASCADE,
        model      VARCHAR(64) NOT NULL DEFAULT 'bge-m3',
        dim        INTEGER NOT NULL DEFAULT 1024,
        embedding  vector(1024) NOT NULL,
        search_vector tsvector,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        CONSTRAINT uq_knowledge_embedding_chunk_model UNIQUE (chunk_id, model)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_hnsw
        ON knowledge_embeddings USING hnsw (embedding vector_cosine_ops)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_search_vector
        ON knowledge_embeddings USING gin (search_vector)
    """,
]


async def main() -> None:
    async with engine.begin() as conn:
        chunks = await conn.scalar(text("SELECT to_regclass('public.knowledge_chunks')"))
        print("knowledge_chunks 存在:", chunks)
        if chunks is None:
            raise SystemExit("缺少 knowledge_chunks 表，请先初始化数据库")
        for stmt in DDL:
            await conn.execute(text(stmt))
        print("knowledge_embeddings 已重建为 vector(1024)")

    async with engine.connect() as conn:
        emb_type = await conn.scalar(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid='knowledge_embeddings'::regclass AND attname='embedding'"
            )
        )
        print("embedding 列类型:", emb_type)
        rows = (
            await conn.execute(
                text(
                    "SELECT column_name, data_type, udt_name "
                    "FROM information_schema.columns "
                    "WHERE table_name='knowledge_embeddings' ORDER BY ordinal_position"
                )
            )
        ).fetchall()
        for r in rows:
            print("  ", tuple(r))
        cnt = await conn.scalar(text("SELECT COUNT(*) FROM knowledge_embeddings"))
        print("当前行数:", cnt)


if __name__ == "__main__":
    asyncio.run(main())
