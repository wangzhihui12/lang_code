from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.core.exceptions import AppError
from src.core.security import require_roles
from src.db.pg_db import get_db
from src.models.users import User
from src.services.refund_service import RefundService

router = APIRouter(prefix="/refund-reviews", tags=["退款"])


class RefundAction(BaseModel):
    reason: str | None = None


def _raise_http_error(error: AppError) -> None:
    raise HTTPException(status_code=error.status_code, detail=error.detail) from error


@router.get("")
async def get_refund(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    status: str | None = Query(default=None, description="退款状态"),
    current_user: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
):
    result = await RefundService(db).get_refund_page(page, page_size, status)
    return APIContract.success(result)


@router.get("/all")
async def get_all_refunds(db: AsyncSession = Depends(get_db)):
    result = await RefundService(db).get_all()
    return APIContract.success(result)


@router.post("/{review_id}/approve", description="通过退款审核（需 reviewer / admin）")
async def approve_refund(
    review_id: str,
    body: RefundAction = None,
    current_user: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await RefundService(db).approve(
            review_id, current_user, (body.reason if body else None)
        )
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)


@router.post("/{review_id}/reject", description="拒绝退款审核（需 reviewer / admin）")
async def reject_refund(
    review_id: str,
    body: RefundAction = None,
    current_user: User = Depends(require_roles("reviewer", "admin")),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await RefundService(db).reject(
            review_id, current_user, (body.reason if body else None)
        )
    except AppError as error:
        _raise_http_error(error)
    return APIContract.success(result)