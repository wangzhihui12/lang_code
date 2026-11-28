import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.models.orders import Order
from src.models.products import Product
from src.models.refunds import RefundReview


class RefundDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, RefundReview)

    def _base_query(self, status: str | None = None):
        query = (
            select(RefundReview, Product.name.label("product_name"))
            .join(Order, Order.order_id == RefundReview.order_id)
            .join(Product, Product.product_id == Order.product_id)
        )
        if status:
            query = query.where(RefundReview.status == status)
        return query

    async def get_all_refunds(
        self, page: int, page_size: int, status: str | None = None
    ):
        offset = (page - 1) * page_size
        query = (
            self._base_query(status)
            .order_by(RefundReview.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self.db.execute(query)
        return result.all()

    async def get_refund_count(self, status: str | None = None) -> int:
        query = (
            select(func.count(RefundReview.id))
            .join(Order, Order.order_id == RefundReview.order_id)
            .join(Product, Product.product_id == Order.product_id)
        )
        if status:
            query = query.where(RefundReview.status == status)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def get_refund_with_product(self, refund_id: str):
        query = self._base_query().where(RefundReview.id == refund_id)
        result = await self.db.execute(query)
        return result.first()

    async def review(
        self,
        refund_id: str,
        status: str,
        reviewer_id: uuid.UUID,
        remark: str | None = None,
    ) -> None:
        await self.db.execute(
            update(RefundReview)
            .where(RefundReview.id == refund_id)
            .values(
                status=status,
                reviewer_id=reviewer_id,
                review_remark=remark,
                reviewed_at=func.now(),
            )
        )
        await self.db.commit()
