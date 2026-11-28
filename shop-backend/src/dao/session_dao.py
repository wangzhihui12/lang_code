from src.dao.base_dao import BaseDao
from src.models.sessions import ChatSession
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


class SessionDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, ChatSession, primary_key="session_id")
    async def get_messages(self, session_id: str) -> list[ChatSession]:
        stmt = (
            select(ChatSession)
            .where(ChatSession.session_id == session_id)
            .order_by(ChatSession.created_at.asc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()
