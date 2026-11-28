from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.models.knowledge import KnowledgeChunk, KnowledgeDocument
from src.models.knowledge_spaces import KnowledgeSpace


class KnowledgeSpaceDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, KnowledgeSpace)

    async def get_by_name(self, name: str) -> KnowledgeSpace | None:
        stmt = select(KnowledgeSpace).where(KnowledgeSpace.name == name)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def count_documents(self, space_id: str) -> int:
        stmt = select(func.count()).select_from(KnowledgeDocument).where(
            KnowledgeDocument.space_id == space_id
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def count_chunks(self, space_id: str) -> int:
        stmt = select(func.count()).select_from(KnowledgeChunk).where(
            KnowledgeChunk.space_id == space_id
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def detach_documents(self, space_id: str) -> None:
        """删除空间时把其下文档与知识块的 space_id 置空，避免外键约束报错。"""
        await self.db.execute(
            KnowledgeDocument.__table__.update()
            .where(KnowledgeDocument.space_id == space_id)
            .values(space_id=None)
        )
        await self.db.execute(
            KnowledgeChunk.__table__.update()
            .where(KnowledgeChunk.space_id == space_id)
            .values(space_id=None)
        )
        await self.db.commit()
