from langchain_deepseek import ChatDeepSeek
from src.config.setting import get_settings

settings = get_settings()

async def build_chat_model():
    api_key = settings.llm_api_key or settings.deepseek_api_key
    base_url = settings.llm_base_url or settings.deepseek_base_url
    model = ChatDeepSeek(
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        api_key=api_key,
        base_url=base_url,
    )
    return model