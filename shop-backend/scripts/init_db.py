"""用 ORM 元数据建表（含 pgvector 扩展与 knowledge_embeddings 向量列）。

比直接 `psql -f 初始化数据库.sql` 更稳：
- 先确保 pgvector 扩展存在（knowledge_embeddings.embedding 依赖 vector 类型）；
- 再用 SQLAlchemy Base.metadata.create_all 建缺失的表（已存在的表会跳过）；
- 不依赖 SQL 脚本里的语句顺序，不会因为某条失败而漏建 knowledge_embeddings。

用法（在 shop-backend 目录下执行）：
    python scripts/init_db.py

注意：
- 需要 PostgreSQL 已安装 pgvector 扩展（否则 CREATE EXTENSION vector 会报错）。
  Homebrew Postgres 可执行 `brew install pgvector` 后重启 PG。
- 本脚本只建"表结构"，不写种子数据（种子数据用 sql-script/初始化数据库.sql 或 scripts/seed.py）。
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text  # noqa: E402

from src.db.pg_db import engine  # noqa: E402
from src.models.base import Base  # noqa: E402

# 导入所有模型模块，确保它们注册到 Base.metadata（否则 create_all 会漏表）
import src.models.users  # noqa: E402,F401
import src.models.products  # noqa: E402,F401
import src.models.orders  # noqa: E402,F401
import src.models.reviews  # noqa: E402,F401
import src.models.refunds  # noqa: E402,F401
import src.models.sessions  # noqa: E402,F401
import src.models.knowledge  # noqa: E402,F401
import src.models.knowledge_spaces  # noqa: E402,F401


async def main() -> None:
    async with engine.begin() as conn:
        # 1) pgvector 扩展（knowledge_embeddings 依赖）
        try:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            print("pgvector 扩展就绪")
        except Exception as exc:  # noqa: BLE001
            print(
                "创建 pgvector 扩展失败：%s\n"
                "请先安装 pgvector（如 `brew install pgvector` 后重启 PostgreSQL）再重试。"
                % exc
            )
            raise

        # 2) 按模型建表（已存在的会跳过）
        await conn.run_sync(Base.metadata.create_all)

    print("建表完成，当前表：")
    for name in sorted(Base.metadata.tables):
        print("  -", name)


if __name__ == "__main__":
    asyncio.run(main())
