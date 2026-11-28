from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.core.exceptions import AppError
from src.core.security import require_roles
from src.db.pg_db import get_db
from src.dto.order_dto import OrderCreateRequest, OrderUpdateRequest
from src.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["订单"])


@router.get("")
async def get_all_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keyword: str | None = Query(default=None, description="按订单号、商品名称或 SKU 模糊搜索"),
    delivery_status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    result = await OrderService(db).get_order_page(
        page, page_size, keyword, delivery_status
    )
    return APIContract.success(result)


@router.get("/{order_id}")
async def get_order_by_id(
    order_id: str = Path(description="订单号"),
    db: AsyncSession = Depends(get_db),
):
    result = await OrderService(db).get_by_id(order_id)
    return APIContract.success(result)


@router.post("", description="创建订单（需 admin / agent）")
async def create_order(
    order: OrderCreateRequest,
    current_user=Depends(require_roles("admin", "agent")),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await OrderService(db).create_order(order)
    except AppError as error:
        from fastapi import HTTPException

        raise HTTPException(status_code=error.status_code, detail=error.detail)
    return APIContract.success(result)


@router.put("/{order_id}", description="更新订单（需 admin / agent）")
async def update_order(
    order_id: str = Path(description="订单号"),
    order: OrderUpdateRequest = None,
    current_user=Depends(require_roles("admin", "agent")),
    db: AsyncSession = Depends(get_db),
):
    order = order or OrderUpdateRequest()
    try:
        result = await OrderService(db).update_order(order_id, order)
    except AppError as error:
        from fastapi import HTTPException

        raise HTTPException(status_code=error.status_code, detail=error.detail)
    return APIContract.success(result)
