from sqlalchemy import func, or_, select
from src.dao.base_dao import BaseDao
from src.models.products import Product
from sqlalchemy.ext.asyncio import AsyncSession


class ProductDao(BaseDao):
    def __init__(self,db:AsyncSession):
        super().__init__(db,Product,primary_key="product_id")

    async def get_product_all(self,page:int,page_size:int,keyword:str|None=None):
        offset = (page-1)*page_size
        query = select(Product).offset(offset).limit(page_size)
        if keyword:
            like = f"%{keyword.strip()}%"
            query = query.where(
                or_(Product.name.ilike(like), Product.sku.ilike(like))
            )
        result = await self.db.execute(query)
        return result.scalars().all()
    async def get_product_count(self, keyword: str | None = None):
        query = select(func.count(Product.product_id))
        if keyword:
            like = f"%{keyword.strip()}%"
            query = query.where(
                or_(Product.name.ilike(like), Product.sku.ilike(like))
            )
        result = await self.db.execute(query)
        return result.scalar_one()