import hashlib
import re
import uuid
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundError
from src.dao.knowledge_dao import (
    KnowledgeChunkDao,
    KnowledgeDocumentDao,
    KnowledgeEmbeddingDao,
)
from src.dto.knowledge_dto import (
    KnowledgeChunkDto,
    KnowledgeDocumentDetail,
    KnowledgeDocumentDto,
    KnowledgeListResponse,
    ManualFragmentCreate,
)
from src.models.knowledge import EMBEDDING_DIM
from src.utils.document_parser import (
    chunk_text,
    extract_text,
    get_file_type,
)

# 上传文件落盘目录：shop-backend/uploads/knowledge
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads" / "knowledge"

DEFAULT_EMBEDDING_MODEL = "bge-m3"


class KnowledgeService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.doc_dao = KnowledgeDocumentDao(db)
        self.chunk_dao = KnowledgeChunkDao(db)
        self.embedding_dao = KnowledgeEmbeddingDao(db)

    # ---------------- 列表 / 详情 ----------------

    async def list_documents(
        self, keyword: str | None = None, space_id: str | None = None
    ) -> KnowledgeListResponse:
        docs = await self.doc_dao.list_documents(keyword, space_id)
        return KnowledgeListResponse(
            list=[KnowledgeDocumentDto.model_validate(d) for d in docs],
            total=len(docs),
        )

    async def get_document_detail(self, document_id: str) -> KnowledgeDocumentDetail:
        document = await self.doc_dao.get_by_primary_key(document_id)
        if not document:
            raise NotFoundError("知识文档不存在")
        chunks = await self.chunk_dao.list_by_document(document_id)
        return KnowledgeDocumentDetail(
            document=KnowledgeDocumentDto.model_validate(document),
            chunks=[KnowledgeChunkDto.model_validate(c) for c in chunks],
        )

    async def delete_document(self, document_id: str) -> bool:
        document = await self.doc_dao.get_by_primary_key(document_id)
        if not document:
            raise NotFoundError("知识文档不存在")
        # 先删物理文件（失败不影响入库删除）
        if document.file_path:
            try:
                Path(document.file_path).unlink(missing_ok=True)
            except OSError:
                pass
        # chunks / embeddings 依赖外键 ON DELETE CASCADE 级联删除
        return await self.doc_dao.delete_by_primary_key(document_id)

    # ---------------- 上传 / 切分 ----------------

    async def upload_document(
        self,
        file_bytes: bytes,
        filename: str,
        space_id: str | None = None,
        title: str | None = None,
    ) -> KnowledgeDocumentDetail:
        file_type = get_file_type(filename)
        document_id = f"DOC-{uuid.uuid4().hex[:12]}"

        # 先落盘
        file_path = None
        if file_type:
            # parents=True：如果父目录不存在，连同父目录一起创建。 比如 uploads/knowledge 里 uploads 都没有，它会先建 uploads 再建 knowledge。 对比：不加这个参数，父目录不存在就会报 FileNotFoundError。
           # exist_ok=True：如果目录已经存在，也不报错。 对比：不加这个参数，目录已存在会抛 FileExistsError。
            UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            safe_name = re.sub(r"[^\w.\-]", "_", Path(filename).name)
            target = UPLOAD_DIR / f"{document_id}_{safe_name}"
            target.write_bytes(file_bytes)
            file_path = str(target)

        # 解析 + 切分，失败也要留一条 failed 文档方便排查
        try:
            if not file_type:
                raise ValueError("不支持的文件类型，仅支持 txt / md / pdf / docx")
            text = extract_text(file_bytes, filename)
            chunks = chunk_text(text)
            print(chunks)
            if not chunks:
                raise ValueError("文档解析后没有可用文本内容")
        except Exception as exc:  # noqa: BLE001
            document = await self.doc_dao.create(
                id=document_id,
                space_id=space_id,
                title=title or Path(filename).stem,
                source=filename,
                source_type=file_type or "unknown",
                file_path=file_path,
                file_size=len(file_bytes),
                file_hash=hashlib.sha256(file_bytes).hexdigest(),
                status="failed",
                chunk_count=0,
                embedded_chunk_count=0,
                error_message=str(exc),
                metadata_={},
            )
            return KnowledgeDocumentDetail(
                document=KnowledgeDocumentDto.model_validate(document),
                chunks=[],
            )

        document = await self.doc_dao.create(
            id=document_id,
            space_id=space_id,
            title=title or Path(filename).stem,
            source=filename,
            source_type=file_type,
            file_path=file_path,
            file_size=len(file_bytes),
            file_hash=hashlib.sha256(file_bytes).hexdigest(),
            status="ready",
            chunk_count=len(chunks),
            embedded_chunk_count=0,
            metadata_={},
        )
        await self._insert_chunks(document, chunks)
        return await self.get_document_detail(document_id)

    async def create_fragment(
        self, request: ManualFragmentCreate
    ) -> KnowledgeDocumentDetail:
        document_id = f"DOC-{uuid.uuid4().hex[:12]}"
        content = request.content.strip()
        document = await self.doc_dao.create(
            id=document_id,
            space_id=request.space_id,
            title=request.title or "手动录入片段",
            source=request.source or "手动录入",
            source_type="manual",
            file_path=None,
            file_size=len(content.encode("utf-8")),
            status="ready",
            chunk_count=1,
            embedded_chunk_count=0,
            metadata_=request.metadata or {},
        )
        await self._insert_chunks(document, [content])
        return await self.get_document_detail(document_id)

    async def _insert_chunks(self, document, contents: list[str]) -> None:
        items = [
            {
                "id": f"CHK-{uuid.uuid4().hex[:12]}",
                "document_id": document.id,
                "space_id": document.space_id,
                "chunk_index": index,
                "content": content,
                "char_count": len(content),
                "token_count": max(1, len(content) // 2),
                "source": document.source,
                "embedding_status": "pending",
                "metadata_": {},
            }
            for index, content in enumerate(contents)
        ]
        await self.chunk_dao.batch_create(items)

    # ---------------- 向量化状态流转（供定时器调用） ----------------

    async def list_pending_chunks(self, limit: int = 100) -> list[KnowledgeChunkDto]:
        chunks = await self.chunk_dao.list_pending(limit)
        return [KnowledgeChunkDto.model_validate(c) for c in chunks]

    async def save_embedding(
        self,
        chunk_id: str,
        embedding: list[float],
        model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> None:
        chunk = await self.chunk_dao.get_by_primary_key(chunk_id)
        if not chunk:
            raise NotFoundError("知识片段不存在")
        if len(embedding) != EMBEDDING_DIM:
            raise ValueError(f"向量维度应为 {EMBEDDING_DIM}，实际 {len(embedding)}")
        await self.embedding_dao.upsert(
            chunk_id, model, embedding, len(embedding), content=chunk.content
        )
        await self.chunk_dao.set_embedding_status(
            chunk_id, "done", error_message=None, embedded=True
        )
        await self._refresh_document_counts(chunk.document_id)

    async def mark_chunk_failed(self, chunk_id: str, error_message: str) -> None:
        chunk = await self.chunk_dao.get_by_primary_key(chunk_id)
        if not chunk:
            raise NotFoundError("知识片段不存在")
        await self.chunk_dao.set_embedding_status(
            chunk_id, "failed", error_message=error_message
        )

    async def _refresh_document_counts(self, document_id: str) -> None:
        total = await self.chunk_dao.count_by_document(document_id)
        embedded = await self.chunk_dao.count_embedded(document_id)
        await self.doc_dao.update_counts(document_id, total, embedded)
