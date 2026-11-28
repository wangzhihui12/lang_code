from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.review_dao import ReviewDao
from src.dto.review_dto import ReviewDto
from src.services.base_service import BaseService


class ReviewService(BaseService):
    def __init__(self, db: AsyncSession):
        super().__init__(ReviewDao(db), ReviewDto)
        self.dao: ReviewDao = self.dao  # type: ignore[assignment]

    async def get_reviews_page(
        self, page: int, page_size: int, product_id: str | None = None
    ) -> dict:
        rows = await self.dao.get_reviews_by_product(page, page_size, product_id)
        total = await self.dao.get_reviews_count(product_id)
        items = []
        for review, product_name in rows:
            dto = ReviewDto.model_validate(review)
            dto.product_name = product_name
            items.append(dto)
        offset = (page - 1) * page_size
        return {
            "list": items,
            "total": total,
            "has_more": offset + len(items) < total,
        }

    async def get_reviews_by_product(self,product_id:str) -> list[ReviewDto]:
        reviews = await self.dao.get_reviews_by_product(1,999,product_id)
        return [ReviewDto.model_validate(review) for review in reviews]
    