from fastapi import APIRouter, Body, Depends, Path, Query
from sqlalchemy.engine import Result
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.APIContract import APIContract
from src.db.pg_db import get_db
from src.services.product_service import ProductService
from src.dto.product_dto import ProductCreateRequest

router = APIRouter(prefix="/products", tags=["商品"])


@router.get("")
async def get_product_all(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    keyword: str | None = Query(default=None, description="按名称或 SKU 模糊搜索"),
    db: AsyncSession = Depends(get_db),
):
    result = await ProductService(db).get_product_page(page, page_size, keyword)
    return APIContract.success(result)


@router.get("/{product_id}")
async def get_product_by_id(product_id:str=Path(description="商品ID"),db:AsyncSession=Depends(get_db)):
    result  =await ProductService(db).get_by_id(product_id)
    return APIContract.success(result)

@router.post("")
async def create_product(product:ProductCreateRequest,db:AsyncSession=Depends(get_db)):
    result = await ProductService(db).create_product(product)
    return APIContract.success(result)

@router.delete("/{product_id}")
async def delete_product(product_id:str=Path(description="商品ID"),db:AsyncSession=Depends(get_db)):
    result = await ProductService(db).delete_by_id(product_id)
    return APIContract.success(result)
@router.put("/{product_id}")
async def update_product(product_id:str=Path(description="商品ID"),product:ProductCreateRequest=Body(description="商品信息"),db:AsyncSession=Depends(get_db)):
    result =await ProductService(db).update_by_id(product_id,**product.model_dump())
    return APIContract.success(result)