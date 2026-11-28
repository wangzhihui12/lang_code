from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.db.pg_db import get_db
from src.services.review_service import ReviewService

router = APIRouter(prefix="/reviews", tags=["评论"])


@router.get("")
async def get_reviews(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    product_id: str | None = Query(default=None, description="按商品 ID 筛选"),
    db: AsyncSession = Depends(get_db),
):
    result = await ReviewService(db).get_reviews_page(page, page_size, product_id)
    return APIContract.success(result)
