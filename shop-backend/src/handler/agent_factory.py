"""构建聊天 Agent。

职责划分（"两个函数"更清晰）：
- build_system_prompt()：纯函数，填充 SYSTEM_PROMPT 占位符，易测试、可复用（RAG/标题等）。
- build_chat_agent()：工厂函数，组装模型 + 工具 + 系统提示词 + checkpointer，返回 Agent。
- get_chat_agent()：进程内单例缓存，避免每个请求都重建 Agent。

使用前需先 `await init_checkpointer()`（见 src/db/checkpointer.py 的 get_checkpointer）。
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Any

from langchain.agents import create_agent

from src.config.setting import get_settings
from src.db.checkpointer import get_checkpointer
from src.handler.llm_factory import build_chat_model
from src.handler.prompt_template import RAG_SYSTEM_PROMPT, SYSTEM_PROMPT,ROUTER_PROMPT

settings = get_settings()

# 进程内缓存的已编译 Agent（配合 checkpointer 复用）
_agent: Any | None = None


def build_system_prompt() -> str:
    """把 SYSTEM_PROMPT 的占位符填充为当前店铺 / 助手名 / 时间。"""
    return SYSTEM_PROMPT.format(
        store_name=getattr(settings, "store_name", None) or "本店",
        assistant_name=getattr(settings, "assistant_name", None) or "小shop",
        current_time=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )

async def build_chat_agent(db,user_id:str,session_id:str,tools:Sequence | None = None):
    model = await build_chat_model()
    if tools is None:
        from src.handler.tools import make_tools
        tools = make_tools(db, user_id, session_id)
    return create_agent(
        model=model,
        tools=list(tools),
        system_prompt=build_system_prompt(),
        checkpointer=get_checkpointer(),
    )



async def build_rag_agent(tools: Sequence | None = None):
    """构建知识库 RAG Agent（以 RAG_SYSTEM_PROMPT 为系统指令）。"""
    model = await build_chat_model()
    return create_agent(
        model=model,
        tools=list(tools or []),
        system_prompt=RAG_SYSTEM_PROMPT,
        checkpointer=get_checkpointer(),
    )
# 意图识别
async def build_intent_agent(tools: Sequence | None = None):
    """构建意图识别 Agent（以 ROUTER_PROMPT 为系统指令）。"""
    model = await build_chat_model()
    return create_agent(
        model=model,
        # tools=list(tools or []),
        system_prompt=ROUTER_PROMPT,
        checkpointer=get_checkpointer(),
    )


