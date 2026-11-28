"""命令行：单轮批量补齐知识块向量（复用 src.job.embed_chunks.run）。

用法（在 shop-backend 目录下执行）：
    python scripts/embed_chunks.py                 # 处理全部 pending 块
    python scripts/embed_chunks.py --limit 50      # 只处理前 50 个
    python scripts/embed_chunks.py --batch-size 8  # 每批向量化 8 条

依赖：需先安装本地 embedding 依赖
    pip install sentence-transformers langchain-huggingface
首次运行会自动下载 BAAI/bge-m3 模型（约 2GB）。
"""

import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config.setting import get_settings  # noqa: E402
from src.job.embed_chunks import run  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="批量补齐知识块 embedding")
    parser.add_argument("--limit", type=int, default=0, help="最多处理多少个块（0=全部）")
    parser.add_argument(
        "--batch-size", type=int, default=get_settings().embedding_batch_size,
        help="每批处理数量",
    )
    args = parser.parse_args()
    total = asyncio.run(run(args.limit, args.batch_size))
    print(f"完成，共向量化 {total} 个 chunk。")


if __name__ == "__main__":
    main()
