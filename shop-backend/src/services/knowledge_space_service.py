from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from src.core.exceptions import ConflictError, NotFoundError
from src.dao.knowledge_space_dao import KnowledgeSpaceDao
from src.dto.knowledge_space_dto import (
    KnowledgeSpaceCreate,
    KnowledgeSpaceDto,
    KnowledgeSpaceUpdate,
)
from src.services.base_service import BaseService


class KnowledgeSpaceService(BaseService[KnowledgeSpaceDto]):
    def __init__(self, db: AsyncSession):
        self.space_dao = KnowledgeSpaceDao(db)
        super().__init__(self.space_dao, KnowledgeSpaceDto)

    async def get_all(self) -> list[KnowledgeSpaceDto]:
        instances = await self.dao.get_all()
        result: list[KnowledgeSpaceDto] = []
        for instance in instances:
            dto = KnowledgeSpaceDto.model_validate(instance)
            dto.document_count = await self.space_dao.count_documents(instance.id)
            dto.chunk_count = await self.space_dao.count_chunks(instance.id)
            result.append(dto)
        return result

    async def create_space(self, request: KnowledgeSpaceCreate) -> KnowledgeSpaceDto:
        try:
            return await self.create(
                name=request.name.strip(), description=request.description
            )
        except IntegrityError:
            await self.dao.db.rollback()
            raise ConflictError("知识空间名称已存在") from None

    async def update_space(
        self, id: str, request: KnowledgeSpaceUpdate
    ) -> KnowledgeSpaceDto:
        try:
            result = await self.update_by_id(
                id, name=request.name.strip(), description=request.description
            )
        except IntegrityError:
            await self.dao.db.rollback()
            raise ConflictError("知识空间名称已存在") from None
        if not result:
            raise NotFoundError("知识空间不存在")
        return result

    async def delete_space(self, id: str) -> bool:
        if not await self.get_by_id(id):
            raise NotFoundError("知识空间不存在")
        await self.space_dao.detach_documents(id)
        return await self.dao.delete_by_primary_key(id)
