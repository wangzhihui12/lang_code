from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.core.exceptions import AppError
from src.db.pg_db import get_db
from src.dto.knowledge_space_dto import KnowledgeSpaceCreate, KnowledgeSpaceUpdate
from src.services.knowledge_space_service import KnowledgeSpaceService

router = APIRouter(prefix="/knowledge-spaces", tags=["知识空间"])


def _raise_http_error(error: AppError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get("/all")
async def get_all_spaces(db: AsyncSession = Depends(get_db)):
    return APIContract.success(await KnowledgeSpaceService(db).get_all())


@router.post("")
async def create_space(
    body: KnowledgeSpaceCreate, db: AsyncSession = Depends(get_db)
):
    try:
        result = await KnowledgeSpaceService(db).create_space(body)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.put("/{space_id}")
async def update_space(
    space_id: str,
    body: KnowledgeSpaceUpdate,
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await KnowledgeSpaceService(db).update_space(space_id, body)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.delete("/{space_id}")
async def delete_space(space_id: str, db: AsyncSession = Depends(get_db)):
    try:
        await KnowledgeSpaceService(db).delete_space(space_id)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success({"success": True})
