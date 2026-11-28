from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.models.products import Product
from src.models.reviews import Review


class ReviewDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Review)

    async def get_reviews_by_product(
        self, page: int, page_size: int, product_id: str | None = None
    ):
        query = (
            select(Review, Product.name.label("product_name"))
            .join(Product, Product.product_id == Review.product_id)
        )
        if product_id:
            query = query.where(Review.product_id == product_id)
        query = query.order_by(Review.created_at.desc())
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        result = await self.db.execute(query)
        return result.all()

    async def get_reviews_count(self, product_id: str | None = None) -> int:
        query = select(func.count(Review.review_id)).join(
            Product, Product.product_id == Review.product_id
        )
        if product_id:
            query = query.where(Review.product_id == product_id)
        result = await self.db.execute(query)
        return result.scalar_one()
