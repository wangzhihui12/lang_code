import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChatSessionDto(BaseModel):
    session_id: str
    user_id: uuid.UUID
    title: str | None = None
    message_count: int
    last_message: str | None = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ChatMessageDto(BaseModel):
    id: int
    session_id: str
    role: str
    content: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
