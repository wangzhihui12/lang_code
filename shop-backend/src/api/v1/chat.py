from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.db.pg_db import get_db
from src.dto.chat_dto import SendRequestDto
from src.handler.user_history_namager import UserHistoryManeger
from src.services.session_service import SessionService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/history")
async def get_history_message_with_user(
    user_id: str = Query(...),
    session_id: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    result = await UserHistoryManeger().get_user_history_message(db, user_id, session_id)
    return APIContract.success(result)


@router.post("/clear-history")
async def clear_history_message_with_user(
    user_id: str = Query(...),
    session_id: str = Query(...),
):
    await UserHistoryManeger().delete_user_history_messages(session_id, user_id)
    return APIContract.success({"session_id": session_id, "cleared": True})


@router.post("/send-message")
async def send_message_to_user(
    sendRequest: SendRequestDto,
    db: AsyncSession = Depends(get_db),
):
    result = await SessionService(db).send_message(
        sendRequest.session_id,
        sendRequest.user_id,
        sendRequest.messages,
        sendRequest.selected_product_id,
    )
    return APIContract.success(result)
