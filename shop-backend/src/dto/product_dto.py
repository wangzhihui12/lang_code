from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from decimal import Decimal
class ProductDto(BaseModel):
    product_id: str
    name: str
    sku: str
    description: str | None = None
    price: Decimal
    stock: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ProductCreateRequest(BaseModel):
    product_id: str | None = Field(default=None, description="商品编号，留空由后端自动生成，如 P1007")
    name:str
    sku:str
    price:Decimal
    stock:int
    description:str

class ProductResponse(BaseModel):
    list:list[ProductDto]
    total:int
    has_more:bool
    model_config = ConfigDict(from_attributes=True)