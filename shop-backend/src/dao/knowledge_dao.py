import uuid

from sqlalchemy import func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.core.text_segment import segment_for_search
from src.models.knowledge import KnowledgeChunk, KnowledgeDocument, KnowledgeEmbedding


class KnowledgeDocumentDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, KnowledgeDocument)

    async def list_documents(
        self, keyword: str | None = None, space_id: str | None = None
    ) -> list[KnowledgeDocument]:
        stmt = select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc())
        if keyword:
            like = f"%{keyword.strip()}%"
            stmt = stmt.where(
                or_(
                    KnowledgeDocument.title.ilike(like),
                    KnowledgeDocument.source.ilike(like),
                )
            )
        if space_id:
            stmt = stmt.where(KnowledgeDocument.space_id == space_id)
        result = await self.db.execute(stmt)
        return list[KnowledgeDocument](result.scalars().all())

    async def update_counts(
        self, document_id: str, chunk_count: int, embedded_chunk_count: int
    ) -> None:
        await self.db.execute(
            update(KnowledgeDocument)
            .where(KnowledgeDocument.id == document_id)
            .values(
                chunk_count=chunk_count,
                embedded_chunk_count=embedded_chunk_count,
            )
        )
        await self.db.commit()


class KnowledgeChunkDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, KnowledgeChunk)

    async def list_by_document(self, document_id: str) -> list[KnowledgeChunk]:
        stmt = (
            select(KnowledgeChunk)
            .where(KnowledgeChunk.document_id == document_id)
            .order_by(KnowledgeChunk.chunk_index)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_pending(self, limit: int = 100) -> list[KnowledgeChunk]:
        """供定时器拉取待向量化的 chunk。"""
        stmt = (
            select(KnowledgeChunk)
            .where(KnowledgeChunk.embedding_status == "pending")
            .order_by(KnowledgeChunk.created_at)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list[KnowledgeChunk](result.scalars().all())

    async def count_by_document(self, document_id: str) -> int:
        stmt = select(func.count()).select_from(KnowledgeChunk).where(
            KnowledgeChunk.document_id == document_id
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def count_embedded(self, document_id: str) -> int:
        stmt = (
            select(func.count())
            .select_from(KnowledgeChunk)
            .where(
                KnowledgeChunk.document_id == document_id,
                KnowledgeChunk.embedding_status == "done",
            )
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def set_embedding_status(
        self,
        chunk_id: str,
        status: str,
        error_message: str | None = None,
        embedded: bool = False,
    ) -> None:
        values = {"embedding_status": status, "error_message": error_message}
        if embedded:
            values["embedded_at"] = func.now()
        await self.db.execute(
            update(KnowledgeChunk).where(KnowledgeChunk.id == chunk_id).values(**values)
        )
        await self.db.commit()


class KnowledgeEmbeddingDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, KnowledgeEmbedding)

    async def upsert(
        self,
        chunk_id: str,
        model: str,
        embedding: list[float],
        dimensions: int,
        content: str | None = None,
    ) -> None:
        exists = await self.db.execute(
            select(KnowledgeEmbedding.id).where(
                KnowledgeEmbedding.chunk_id == chunk_id,
                KnowledgeEmbedding.model == model,
            )
        )
        if exists.scalar_one_or_none() is None:
            self.db.add(
                KnowledgeEmbedding(
                    id=f"EMB-{uuid.uuid4().hex[:12]}",
                    chunk_id=chunk_id,
                    model=model,
                    dimensions=dimensions,
                    embedding=embedding,
                )
            )
        else:
            await self.db.execute(
                update(KnowledgeEmbedding)
                .where(
                    KnowledgeEmbedding.chunk_id == chunk_id,
                    KnowledgeEmbedding.model == model,
                )
                .values(embedding=embedding, dimensions=dimensions)
            )

        # 同步生成全文检索用的 search_vector(tsvector)，新数据无需再手动回填。
        # 用 jieba 分词 + to_tsvector('simple'::regconfig, ...) 生成词元与位置。
        if content is not None:
            await self.db.flush()
            await self.db.execute(
                text(
                    "UPDATE knowledge_embeddings "
                    "SET search_vector = to_tsvector('simple'::regconfig, :seg) "
                    "WHERE chunk_id = :cid AND model = :m"
                ),
                {"seg": segment_for_search(content), "cid": chunk_id, "m": model},
            )

        await self.db.commit()
    # 新增向量检索
    async def search(self, query_vec: list[float], top_k: int = 4):
        distance = KnowledgeEmbedding.embedding.cosine_distance(query_vec).label("distance")
        stmt = (
            select(KnowledgeChunk.content, distance)
            .join(KnowledgeEmbedding, KnowledgeEmbedding.chunk_id == KnowledgeChunk.id)
            .order_by(distance)
            .limit(top_k)
        )
        result = await self.db.execute(stmt)
        return [{"content": row.content, "score": 1 - row.distance} for row in result.all()]