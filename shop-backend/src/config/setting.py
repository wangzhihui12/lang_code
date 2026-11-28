from functools import lru_cache
from typing import ClassVar, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# from app.core.paths import REPO_ROOT

# Settings 继承自 BaseSettings（来自 pydantic-settings）。它会在实例化时自动从环境变量和 env_file 指定的文件里读取配置。
# env_file=".env" 就是“去读 .env 文件”的开关。
# 每个类属性名就是配置项的名字，匹配时大小写不敏感。
# extra="ignore" + “找不到就用默认值”，意味着 .env 里拼错键名不会报错，会悄悄回退到默认值，排查时容易迷惑。
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/shop_db"
    cors_origins: list[str] = ["http://localhost:39173"]
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com"
    llm_model: str = "deepseek-v4-flash"
    # 兼容 .env 里常用的 DEEPSEEK_* 命名：llm_* 为空时回退到这里，避免 api_key 为空
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    # 大纲默认关闭思考模式以满足首个结果 10 秒内返回的目标；
    # 遇到复杂主题时可通过环境变量开启，不把供应商参数写死在工作流里。
    llm_thinking_enabled: bool = False
    llm_timeout_seconds: float = 60

    # ---------- Embedding（本地 BGE-M3，dense 检索）----------
    # 模型维度必须与 knowledge_embeddings.embedding 的 vector(N) 一致
    embedding_model: str = "BAAI/bge-m3"
    embedding_device: str = "cpu"           # 有 GPU 可改 cuda / mps
    embedding_dim: int = 1024               # BGE-M3 dense 向量维度
    embedding_batch_size: int = 16          # 批量向量化的批大小
    embedding_job_interval_seconds: int = 60  # 定时扫描 pending 块的间隔
    # 单份 PPT 同时生成的页数。调高能缩短总时长，但容易触发供应商限流，
    # 且失败会成片出现；3 是延迟与稳定性之间比较稳妥的取值。
    slide_concurrency: int = 3
    jwt_secret: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    # 本项目不做 refresh token，access token 默认 7 天
    jwt_expire_minutes: int = 60 * 24 * 7
    PROMPT_SYSTEM_KEY: ClassVar[str] = "prompt_system"
    PROMPT_RAG_SYSTEM_KEY: ClassVar[str] = "prompt_rag_system"
    # AI 生图与图库各自独立配置：两者是互相降级的关系，
    # 只配一个也要能正常工作，因此不共用 LLM 的凭证。
    # openai = OpenAI 兼容 /images/generations；bailian = 百炼 DashScope 原生接口
    image_provider: Literal["openai", "bailian"] = "openai"
    image_api_key: str = ""
    image_base_url: str = "https://api.openai.com/v1"
    image_model: str = "gpt-image-1"
    # 百炼业务空间 ID：填写后使用专属域名，覆盖 image_base_url
    image_workspace_id: str = ""
    unsplash_access_key: str = ""
    image_timeout_seconds: float = 60

    storage_driver: Literal["local", "cos"] = "local"
    # storage_local_dir: str = str(REPO_ROOT / "backend" / "var" / "storage")
    cos_bucket: str = ""
    cos_region: str = ""
    cos_secret_id: str = ""
    cos_secret_key: str = ""

    # 上传体积上限。定得过大会让解析长时间占住请求线程
    max_upload_mb: int = 10
    max_image_mb: int = 8
    llm_temperature: float = 0.5

    SEARCH_MODE: ClassVar[str] = "search_mode"
    TOP_N: ClassVar[str] = "top_n"
    THRESHOLD_VECTOR: ClassVar[str] = "threshold_vector"
    THRESHOLD_FULLTEXT: ClassVar[str] = "threshold_fulltext"

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_image_bytes(self) -> int:
        return self.max_image_mb * 1024 * 1024

#  @lru_cache 是 Python 标准库 functools 提供的装饰器，作用是把函数的返回值缓存起来：
@lru_cache
def get_settings() -> Settings:
    # 缓存避免每个请求重复解析环境变量
    return Settings()
