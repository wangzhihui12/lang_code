import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from src.core.exceptions import AuthError
from src.dao.session_dao import SessionDao
from src.dto.session_dto import ChatSessionDto
from src.services.base_service import BaseService
from src.services.user_service import UserService
from src.handler.chat_model_handler import ChatModelHandler


class SessionService(BaseService):
    """负责会话：Agent 回复 + 维护 chat_sessions（会话摘要）。"""

    def __init__(self, db: AsyncSession):
        super().__init__(SessionDao(db), ChatSessionDto)
        self.db = db

    async def get_messages(self, session_id: str) -> list[ChatSessionDto]:
        messages = await self.dao.get_messages(session_id)
        return [ChatSessionDto.model_validate(m) for m in messages]

    async def send_message(
        self, session_id: str, user_id: str, message: str, selected_product_id: str | None = None
    ) -> dict:
        user = await UserService(self.db).get_by_id(user_id)
        if not user:
            raise AuthError("用户不存在")

        handler = ChatModelHandler(self.db)
        data = await handler.get_llm_response(user_id, session_id, message, selected_product_id)
        reply = data.get("reply", "")

        # 保存会话摘要（chat_sessions）
        await self.save_message(session_id, user_id, message, reply)

        return {
            "reply": reply,
            "session_id": session_id,
            "candidates": data.get("candidates"),
        }

    async def save_message(self, session_id: str, user_id: str, message: str, last_message: str):
        """维护 chat_sessions：不存在则创建，存在则 message_count+1 并更新 last_message。"""
        session = await self.get_by_id(session_id)
        if not session:
            return await self.create(
                session_id=session_id,
                user_id=uuid.UUID(user_id),
                title=(message or "")[:255] or None,
                message_count=1,
                last_message=last_message,
            )
        return await self.update_by_id(
            session_id,
            message_count=(session.message_count or 0) + 1,
            last_message=last_message,
        )
