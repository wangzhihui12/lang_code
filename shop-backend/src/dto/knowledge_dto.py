from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DocumentUploadMeta(BaseModel):
    """上传文档时可一并提交的表单字段（file 走 multipart）。"""

    space_id: str | None = Field(default=None, max_length=64)
    title: str | None = Field(default=None, max_length=255)


class ManualFragmentCreate(BaseModel):
    """手动录入一个知识片段（会自动建一个来源为 manual 的文档 + 一个 chunk）。"""

    content: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=255)
    source: str | None = Field(default=None, max_length=512)
    space_id: str | None = Field(default=None, max_length=64)
    metadata: dict[str, Any] = Field(default_factory=dict)


class KnowledgeChunkDto(BaseModel):
    id: str
    document_id: str
    space_id: str | None
    chunk_index: int
    content: str
    char_count: int
    token_count: int
    source: str | None
    embedding_status: str
    embedded_at: datetime | None
    error_message: str | None
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class KnowledgeDocumentDto(BaseModel):
    id: str
    space_id: str | None
    title: str
    source: str
    source_type: str
    file_path: str | None
    file_size: int
    file_hash: str | None
    status: str
    chunk_count: int
    embedded_chunk_count: int
    error_message: str | None
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class KnowledgeDocumentDetail(BaseModel):
    document: KnowledgeDocumentDto
    chunks: list[KnowledgeChunkDto]


class KnowledgeListResponse(BaseModel):
    list: list[KnowledgeDocumentDto]
    total: int
