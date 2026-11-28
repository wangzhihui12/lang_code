from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.base_dao import BaseDao
from src.models.orders import Order
from src.models.products import Product


class OrderDao(BaseDao):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Order, primary_key="order_id")

    def _filtered_query(self, keyword: str | None, delivery_status: str | None):
        query = select(Order, Product.name.label("product_name")).join(
            Product, Product.product_id == Order.product_id
        )
        if keyword and keyword.strip():
            pattern = f"%{keyword.strip()}%"
            query = query.where(
                or_(
                    Order.order_id.ilike(pattern),
                    Product.name.ilike(pattern),
                    Product.sku.ilike(pattern),
                )
            )
        if delivery_status:
            query = query.where(Order.delivery_status == delivery_status)
        return query

    async def get_order_all(
        self,
        page: int,
        page_size: int,
        keyword: str | None = None,
        delivery_status: str | None = None,
    ):
        query = self._filtered_query(keyword, delivery_status)
        query = query.order_by(Order.created_at.desc()).offset(
            (page - 1) * page_size
        ).limit(page_size)
        result = await self.db.execute(query)
        return result.all()

    async def get_order_count(
        self, keyword: str | None = None, delivery_status: str | None = None
    ) -> int:
        query = select(func.count(Order.order_id)).join(
            Product, Product.product_id == Order.product_id
        )
        if keyword and keyword.strip():
            pattern = f"%{keyword.strip()}%"
            query = query.where(
                or_(
                    Order.order_id.ilike(pattern),
                    Product.name.ilike(pattern),
                    Product.sku.ilike(pattern),
                )
            )
        if delivery_status:
            query = query.where(Order.delivery_status == delivery_status)
        result = await self.db.execute(query)
        return result.scalar_one()

    async def get_orders_by_product_and_user(self,product_id:str,user_id:str) -> Order:
        query = select(Order,Product.name.label("product_name")).join(Product, Product.product_id == Order.product_id).where(Order.product_id == product_id,Order.user_id == user_id) .order_by(Order.created_at.desc())
        result = await self.db.execute(query)
        return result.scalars().all()