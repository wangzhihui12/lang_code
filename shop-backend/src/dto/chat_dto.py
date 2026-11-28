from datetime import datetime
from pydantic import BaseModel



class SendRequestDto(BaseModel):
    messages: str
    user_id: str
    session_id: str
    selected_product_id: str | None = None   # 前端单选后回传（agent 方案下非必须）

class ProductCandidate(BaseModel):
    product_id: str
    name: str
    price: float
    stock: int

class ChatReply(BaseModel):
    reply: str
    session_id: str
    candidates: list[ProductCandidate] | None = None
