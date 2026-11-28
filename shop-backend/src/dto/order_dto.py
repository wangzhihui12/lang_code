from pydantic import BaseModel, ConfigDict
from datetime import datetime
import uuid
from decimal import Decimal
class OrderDto(BaseModel):
    order_id:str
    user_id:uuid.UUID
    product_id:str
    product_name: str | None = None
    sku: str | None = None
    amount:Decimal
    delivery_status:str
    logistics_info:dict
    created_at:datetime
    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    list:list[OrderDto]
    total:int
    has_more:bool
    model_config = ConfigDict(from_attributes=True)


class OrderCreateRequest(BaseModel):
    user_id: str
    product_id: str
    amount: Decimal
    delivery_status: str | None = "unsigned"
    logistics_info: dict | None = None


class OrderUpdateRequest(BaseModel):
    delivery_status: str | None = None
    amount: Decimal | None = None
    logistics_info: dict | None = None