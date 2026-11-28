from typing import AsyncGenerator
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from src.config.setting import get_settings

settings = get_settings()

engine = create_async_engine(
 settings.database_url,
 pool_size=10,
 pool_recycle=3600,
 max_overflow=20
)

async_session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

async def get_db()->AsyncGenerator[AsyncSession, None]:
    db = None
    try:
        db = async_session()
        yield db
    except Exception as e:
        print(f"数据操作错误:{e}")
        if db is not None and db.in_transaction():  # 如果存在未完成的事务，则回滚
            await db.rollback()
        raise
    finally:
        if db is not None:
            await db.close()