"""本地 BGE-M3 embedding 封装（基于 LangChain HuggingFaceEmbeddings）。

设计要点：
- **懒加载**：只有真正需要向量时才 import torch / sentence-transformers，
  未安装本地模型依赖时不会影响应用启动和其它接口。
- **dense 检索**：BGE-M3 的稠密向量维度为 1024，必须与 EMBEDDING_DIM、
  以及 knowledge_embeddings.embedding 的 vector(N) 保持一致。
- **归一化**：BGE 系列用余弦相似度，统一做 L2 归一化。
"""

from __future__ import annotations

import asyncio

from src.config.setting import get_settings

# 单例：模型较大，进程内只加载一次
_embeddings = None


def get_embeddings():
    """返回（懒加载的）HuggingFaceEmbeddings 实例。"""
    global _embeddings
    if _embeddings is None:
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
        except ImportError as exc:  # pragma: no cover - 环境相关
            raise RuntimeError(
                "未安装本地 embedding 依赖，请先执行：\n"
                "    pip install sentence-transformers langchain-huggingface"
            ) from exc

        settings = get_settings()
        _embeddings = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": settings.embedding_device},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings


async def initialize_embeddings():
    """预加载模型（可选）：在应用启动或定时任务开始前调用。"""
    return await asyncio.to_thread(get_embeddings)


def get_embedding_dimension() -> int:
    """当前 embedding 维度（与 EMBEDDING_DIM 一致）。"""
    return get_settings().embedding_dim


def embed_documents_sync(texts: list[str]) -> list[list[float]]:
    """同步批量向量化（供脚本 / 线程内调用）。"""
    if not texts:
        return []
    return get_embeddings().embed_documents(texts)


def embed_query_sync(text: str) -> list[float]:
    """同步单条查询向量化。"""
    return get_embeddings().embed_query(text)


async def embed_documents(texts: list[str]) -> list[list[float]]:
    """异步批量向量化：把 CPU 密集的推理放到线程池，避免阻塞事件循环。"""
    if not texts:
        return []
    return await asyncio.to_thread(embed_documents_sync, texts)


async def embed_query(text: str) -> list[float]:
    """异步单条查询向量化。"""
    return await asyncio.to_thread(embed_query_sync, text)
