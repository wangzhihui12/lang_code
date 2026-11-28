from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.services.session_service import SessionService
from src.db.pg_db import get_db
from src.core.APIContract import APIContract

router = APIRouter(prefix="/sessions", tags=["会话"])


@router.get('')
def get_session():
    return {"message": "Hello, World!"}


@router.get('/all')
async def get_all_sessions(db: AsyncSession = Depends(get_db)):
    result = await SessionService(db).get_all()
    return APIContract.success(result)


@router.get('/{session_id}/messages', description="获取指定会话的完整对话记录")
async def get_session_messages(session_id: str, db: AsyncSession = Depends(get_db)):
    messages = await SessionService(db).get_messages(session_id)
    return APIContract.success({"session_id": session_id, "messages": messages})
