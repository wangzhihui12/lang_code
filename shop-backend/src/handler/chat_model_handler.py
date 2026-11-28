import json

from sqlalchemy.ext.asyncio import AsyncSession
from src.handler.agent_factory import build_chat_agent, build_intent_agent
# from src.handler.callback_handler import CustomCallbackHandler
# from src.handler.rag import RagRuntimeContext
from src.utils.logger import get_logger
# from src.utils.serializers import json_serializer

logger = get_logger(__name__)


class ChatModelHandler:
    def __init__(self, db: AsyncSession):
        self.db = db

    #意图识别会话方式
    async def get_intent_response(self, user_id,session_id, message):
        agent = await build_intent_agent()
        config = {
            "configurable": {"thread_id": f"{session_id}/{user_id}"}
        }
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": message}]},
            config=config,
        )
        return result

    # 通用会话方式
    async def get_llm_response(
        self, user_id: str, session_id: str, message: str, selected_product_id: str | None = None
    ) -> dict:
        agent = await build_chat_agent(self.db, user_id, session_id)
        config = {
            "configurable": {"thread_id": f"{user_id}/{session_id}"},
            "recursion_limit": 12,
        }
        content = message
        if selected_product_id:
            # 具体规则见 SYSTEM_PROMPT「工具使用与工作流」第 7 条，这里只传标记 + id
            content = f"{message}\n[已选商品 product_id={selected_product_id}]"
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": content}]},
            config=config,
        )
        print(result,'火箭🚀')
        messages = result.get("messages", [])
        reply = ""
        if messages:
            last = messages[-1]
            reply = last.content if hasattr(last, "content") else last.get("content", "")
        return {"reply": reply, "candidates": self._extract_candidates(messages)}

    @staticmethod
    def _extract_candidates(messages) -> list | None:
        """从【本轮】search_product 的工具结果里提取商品候选，供前端单选。"""
        from langchain_core.messages import ToolMessage, HumanMessage

        # 只取最后一条用户消息之后的内容，避免拿到历史轮次的旧候选
        start = 0
        for i, m in enumerate(messages):
            if isinstance(m, HumanMessage):
                start = i

        candidates = None
        for m in messages[start + 1:]:
            if isinstance(m, ToolMessage) and getattr(m, "name", "") == "search_product":
                data = m.content
                if isinstance(data, str):
                    try:
                        data = json.loads(data)
                    except Exception:
                        continue
                items = data.get("items") if isinstance(data, dict) else None
                if items:
                    candidates = items
        return candidates
   