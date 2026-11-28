from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.core.exceptions import AppError
from src.db.pg_db import get_db
from src.dto.knowledge_dto import ManualFragmentCreate
from src.services.knowledge_service import KnowledgeService

router = APIRouter(prefix="/knowledge", tags=["知识库"])


def _raise_http_error(error: AppError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


class SaveEmbeddingRequest(BaseModel):
    embedding: list[float]
    model: str | None = None


@router.get("/documents")
async def list_documents(
    keyword: str | None = Query(default=None),
    space_id: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    return APIContract.success(
        await KnowledgeService(db).list_documents(keyword, space_id)
    )


@router.post("/documents")
async def upload_document(
    file: UploadFile = File(..., description="支持 txt / md / pdf / docx"),
    space_id: str | None = Form(default=None),
    title: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    detail = await KnowledgeService(db).upload_document(
        content, file.filename or "unknown", space_id, title
    )
    return APIContract.success(detail)


@router.get("/documents/{document_id}")
async def get_document(document_id: str, db: AsyncSession = Depends(get_db)):
    try:
        result = await KnowledgeService(db).get_document_detail(document_id)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.delete("/documents/{document_id}")
async def delete_document(document_id: str, db: AsyncSession = Depends(get_db)):
    try:
        await KnowledgeService(db).delete_document(document_id)
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success({"success": True})


@router.post("/fragments")
async def create_fragment(
    body: ManualFragmentCreate, db: AsyncSession = Depends(get_db)
):
    return APIContract.success(await KnowledgeService(db).create_fragment(body))


@router.get("/chunks/pending")
async def list_pending_chunks(
    limit: int = Query(default=100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    return APIContract.success(
        await KnowledgeService(db).list_pending_chunks(limit)
    )


@router.post("/chunks/{chunk_id}/embedding")
async def save_chunk_embedding(
    chunk_id: str,
    body: SaveEmbeddingRequest,
    db: AsyncSession = Depends(get_db),
):
    from src.services.knowledge_service import DEFAULT_EMBEDDING_MODEL

    try:
        await KnowledgeService(db).save_embedding(
            chunk_id, body.embedding, body.model or DEFAULT_EMBEDDING_MODEL
        )
    except AppError as error:
        _raise_http_error(error)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return APIContract.success({"success": True})
