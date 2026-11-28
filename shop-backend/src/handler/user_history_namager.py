from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.checkpointer import get_checkpointer
from src.dao.session_dao import SessionDao
from src.handler.agent_factory import build_chat_agent


class UserHistoryManeger:
    async def get_user_history_message(
        self, db: AsyncSession, user_id: str, session_id: str
    ) -> list[dict]:
        agent = await build_chat_agent(db, user_id, session_id)
        try:
            state = await agent.aget_state(
                {"configurable": {"thread_id": f"{user_id}/{session_id}"}}
            )
        except Exception:
            state = None
        messages = state.values.get("messages", []) if state and state.values else []
        display_messages = []
        for message in messages:
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage) and not getattr(message, "tool_calls", None):
                role = "assistant"
            else:
                continue
            content = message.content
            if isinstance(content, list):
                content = "".join(
                    part.get("text", "") for part in content if isinstance(part, dict)
                )
            display_messages.append({"role": role, "content": content})

        if display_messages:
            return display_messages

        # 老会话可能只有 ChatSession 摘要，没有 LangGraph checkpoint。
        session = await SessionDao(db).get_by_primary_key(session_id)
        if session and str(session.user_id) == str(user_id):
            fallback = []
            if session.title:
                fallback.append({"role": "user", "content": session.title})
            if session.last_message:
                fallback.append({"role": "assistant", "content": session.last_message})
            return fallback
        return []

    async def delete_user_history_messages(self, session_id: str, user_id: str) -> None:
        """清空指定用户会话的 LangGraph checkpoint。"""
        await get_checkpointer().adelete_thread(f"{user_id}/{session_id}")
