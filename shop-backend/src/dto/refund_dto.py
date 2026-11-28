import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RefundReviewDto(BaseModel):
    id: str
    order_id: str
    user_id: uuid.UUID
    amount: Decimal
    reason: str | None = None
    status: str
    risk_level: str
    delivery_status_snapshot: str
    agent_session_id: str | None = None
    agent_reasoning: str | None = None
    review_remark: str | None = None
    product_name: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None
    reviewer_id: uuid.UUID | None = None
    model_config = ConfigDict(from_attributes=True)

class RefundsResponse(BaseModel):
    list: list[RefundReviewDto]
    total: int
    has_more: bool
    model_config = ConfigDict(from_attributes=True)
