"""用 jieba 分词，把已有向量行的 chunk.content 回填到 knowledge_embeddings.search_vector。

search_vector 存的是 PostgreSQL 的 tsvector（词元 + 位置），不是原文。
中文没有内置分词器，所以先用 jieba 把 content 切成词、用空格拼起来，
再交给 to_tsvector('simple', ...) 生成 tsvector。

用法（在 shop-backend 目录下执行）：
    ./.venv/bin/python scripts/backfill_search_vector.py
    ./.venv/bin/python scripts/backfill_search_vector.py --only-null   # 只补空的行

依赖：jieba
    uv pip install --python .venv/bin/python jieba
"""

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, text  # noqa: E402

from src.db.embeddings_schema import ensure_embeddings_schema  # noqa: E402
from src.db.pg_db import async_session  # noqa: E402
from src.models.knowledge import KnowledgeChunk, KnowledgeEmbedding  # noqa: E402

try:
    import jieba
except ImportError:  # pragma: no cover
    raise SystemExit(
        "未安装 jieba，请先执行：\n"
        "    uv pip install --python .venv/bin/python jieba"
    )


def to_index_text(content: str) -> str:
    """jieba 分词后空格拼接，供 to_tsvector('simple', ...) 使用。"""
    tokens = [tok.strip() for tok in jieba.cut(content or "") if tok.strip()]
    return " ".join(tokens)


async def run(only_null: bool, batch: int) -> None:
    # 先确保 search_vector 列 / GIN 索引存在（防止后端还没重启）
    await ensure_embeddings_schema()

    async with async_session() as db:
        stmt = (
            select(KnowledgeEmbedding.id, KnowledgeChunk.content)
            .join(KnowledgeChunk, KnowledgeChunk.id == KnowledgeEmbedding.chunk_id)
        )
        if only_null:
            stmt = stmt.where(KnowledgeEmbedding.search_vector.is_(None))

        rows = (await db.execute(stmt)).all()
        total = len(rows)
        print(f"待回填 {total} 条")

        done = 0
        for emb_id, content in rows:
            seg = to_index_text(content)
            # to_tsvector 生成 tsvector（含词元位置）；空内容则置 NULL
            await db.execute(
                text(
                    "UPDATE knowledge_embeddings "
                    "SET search_vector = CASE WHEN :seg = '' THEN NULL "
                    "ELSE to_tsvector('simple', :seg) END "
                    "WHERE id = :id"
                ),
                {"seg": seg, "id": emb_id},
            )
            done += 1
            if done % batch == 0:
                await db.commit()
                print(f"已回填 {done}/{total}")

        await db.commit()
        print(f"完成，共回填 {done} 条")


def main() -> None:
    parser = argparse.ArgumentParser(description="回填 knowledge_embeddings.search_vector")
    parser.add_argument("--only-null", action="store_true", help="只回填 search_vector 为空的行")
    parser.add_argument("--batch", type=int, default=100, help="每多少条提交一次")
    args = parser.parse_args()
    asyncio.run(run(args.only_null, args.batch))


if __name__ == "__main__":
    main()
