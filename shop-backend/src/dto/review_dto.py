from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReviewDto(BaseModel):
    review_id: str
    product_id: str
    user_id: str
    product_name: str | None = None
    rating: int
    content: str | None = None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
