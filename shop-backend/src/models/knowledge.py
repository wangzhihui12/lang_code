from __future__ import annotations

from datetime import datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from src.config.setting import get_settings
from src.models.base import Base

# 必须与所选 embedding 模型维度一致：BAAI/bge-m3（dense）= 1024。
# 统一从配置项 embedding_dim 读取，避免代码与 .env 不一致。
EMBEDDING_DIM = get_settings().embedding_dim


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    space_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("knowledge_spaces.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(512), nullable=False)
    source_type: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ready")
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    embedded_chunk_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class KnowledgeEmbedding(Base):
    """chunk 的向量表示，与 chunk 分离存储，便于按模型重建/多模型共存。

    同一 chunk 可按不同 model 各存一条，用 (chunk_id, model) 唯一约束区分。
    """

    __tablename__ = "knowledge_embeddings"
    # QLAlchemy 用来配置数据表级别的约束、索引等信息。
    # UniqueConstraint("chunk_id", "model", ...)：设置联合唯一约束。
# chunk_id：某个文本块的 ID。
# model：生成向量时使用的模型名称。
# name="uq_knowledge_embedding_chunk_model"：给这个约束起一个数据库中的名称。
# chunk_id 和 model 组合起来不能重复。
    __table_args__ = (
        UniqueConstraint("chunk_id", "model", name="uq_knowledge_embedding_chunk_model"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("knowledge_chunks.id", ondelete="CASCADE"), nullable=False
    )
    model: Mapped[str] = mapped_column(String(64), nullable=False, default="bge-m3")
    dimensions: Mapped[int] = mapped_column(
        "dim", Integer, nullable=False, default=EMBEDDING_DIM
    )
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    # 全文检索用：由 chunk 内容经 jieba 分词后生成的 tsvector（词元 + 位置）。
    # 注意：存的是 tsvector，不是原文；原文在 knowledge_chunks.content。
    search_vector: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False
    )
    space_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("knowledge_spaces.id", ondelete="SET NULL"), nullable=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str | None] = mapped_column(String(512), nullable=True)
    embedding_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending"
    )
    embedded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

# id # 文本块主键 # 否
# document_id # 所属文档 ID # 否
# space_id # 所属知识空间 ID # 是
# chunk_index # 在文档中的顺序 # 否
# content # 原文内容、 # 否
# char_count # 字符数 # 否（默认 0）
# token_count # token 数 # 否（默认 0）
# source # 来源信息 # 是
# embedding_status # 向量化状态 # 否（默认 pending）
# embedded_at # 向量化完成时间 # 是
# error_message # 错误信息 # 是
# metadata_ # 扩展 JSON 信息 # 否（默认 {}）
# created_at # 创建时间 # 否
# updated_at # 更新时间 # 否
