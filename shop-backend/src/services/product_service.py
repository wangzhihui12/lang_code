from sqlalchemy.ext.asyncio import AsyncSession

from src.dao.product_dao import ProductDao
from src.dto.product_dto import (
    ProductCreateRequest,
    ProductDto,
    ProductResponse,
)
from src.services.base_service import BaseService


class ProductService(BaseService):
    def __init__(self, db: AsyncSession):
        super().__init__(ProductDao(db), ProductDto)

    async def get_product_page(
        self, page: int, page_size: int, keyword: str | None = None
    ) -> ProductResponse:
        items = await self.dao.get_product_all(page, page_size, keyword)
        total = await self.dao.get_product_count(keyword)
        offset = (page - 1) * page_size
        return ProductResponse(
            list=[ProductDto.model_validate(item) for item in items],
            total=total,
            has_more=offset + len(items) < total,
        )

    async def create_product(self, request: ProductCreateRequest) -> ProductDto:
        payload = request.model_dump()
        if not payload.get("product_id"):
            payload["product_id"] = await self._next_product_id()
        return await self.create(**payload)

    async def _next_product_id(self) -> str:
        """按现有最大编号自增，如 P1001 -> P1002，保持和文档示例一致。"""
        products = await self.dao.get_all()
        max_num = 1000
        for p in products:
            pid = p.product_id or ""
            if pid.startswith("P") and pid[1:].isdigit():
                max_num = max(max_num, int(pid[1:]))
        return f"P{max_num + 1}"
