from src.config.setting import get_settings
import urllib.parse
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from src.utils.logger import get_logger
logger = get_logger(__name__)

settings = get_settings()
_saver: AsyncPostgresSaver | None = None
_saver_cm = None
def _build_conn_string()->str:
    parsed = urllib.parse.urlparse( settings.database_url)
    return (
          f"user={parsed.username} password={parsed.password} "
        f"host={parsed.hostname} port={parsed.port} dbname={parsed.path.lstrip('/')}"
    )

async def init_checkpointer() -> AsyncPostgresSaver:
    """应用启动时初始化 checkpointer，并自动建表（checkpoints 等）。"""
    global _saver, _saver_cm
    if _saver is not None:
        return _saver

    _saver_cm = AsyncPostgresSaver.from_conn_string(_build_conn_string())
    _saver = await _saver_cm.__aenter__()
    # 首次启动自动创建 checkpointer 所需的表结构
    await _saver.setup()
    logger.info("LangGraph AsyncPostgresSaver 初始化完成")
    return _saver


async def close_checkpointer() -> None:
    global _saver, _saver_cm
    if _saver_cm is not None:
        await _saver_cm.__aexit__(None, None, None)
    _saver = None
    _saver_cm = None
    logger.info("LangGraph AsyncPostgresSaver 已关闭")


def get_checkpointer() -> AsyncPostgresSaver:
    if _saver is None:
        raise RuntimeError("Checkpointer 未初始化，请先调用 init_checkpointer()")
    return _saver
