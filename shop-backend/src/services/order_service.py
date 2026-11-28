import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.order_dao import OrderDao
from src.dto.order_dto import (
    OrderCreateRequest,
    OrderDto,
    OrderResponse,
    OrderUpdateRequest,
)
from src.core.exceptions import AppError, AuthError, ConflictError
from src.services.base_service import BaseService


class OrderService(BaseService):
    def __init__(self, db: AsyncSession):
        super().__init__(OrderDao(db), OrderDto)
        self.dao: OrderDao = self.dao  # type: ignore[assignment]

    async def get_order_page(
        self,
        page: int,
        page_size: int,
        keyword: str | None = None,
        delivery_status: str | None = None,
    ) -> OrderResponse:
        rows = await self.dao.get_order_all(
            page, page_size, keyword, delivery_status
        )
        total = await self.dao.get_order_count(keyword, delivery_status)
        items = []
        for row in rows:
            item = OrderDto.model_validate(row[0])
            item.product_name = row[1]
            items.append(item)
        offset = (page - 1) * page_size
        return OrderResponse(
            list=items,
            total=total,
            has_more=offset + len(items) < total,
        )

    async def create_order(self, request: OrderCreateRequest) -> OrderDto:
        payload = request.model_dump()
        payload["user_id"] = uuid.UUID(payload["user_id"])
        if payload.get("logistics_info") is None:
            payload["logistics_info"] = {}
        return await self.create(**payload)

    async def update_order(
        self, order_id: str, request: OrderUpdateRequest
    ) -> OrderDto:
        payload = {k: v for k, v in request.model_dump(exclude_unset=True).items()
                   if v is not None}
        if not payload:
            return await self.get_by_id(order_id)
        updated = await self.update_by_id(order_id, **payload)
        if not updated:
            from src.core.exceptions import AppError
            raise AppError("订单不存在")
        return OrderDto.model_validate(updated)

    async def get_orders_by_product_and_user(self,product_id:str,user_id:str) -> OrderDto:
        orders  = await self.dao.get_orders_by_product_and_user(product_id,uuid.UUID(user_id))
        if not orders:
           raise AppError("订单不存在")
        return [OrderDto.model_validate(order) for order in orders]

