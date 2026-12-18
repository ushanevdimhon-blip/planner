from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.notifications.models import NotificationStatus


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    status: NotificationStatus
    created_at: datetime


class NotificationPage(BaseModel):
    items: list[NotificationOut]
    total: int
    limit: int
    offset: int


class UnreadCount(BaseModel):
    count: int


class MarkReadIn(BaseModel):
    """Либо ids (одно или несколько уведомлений), либо all=true (все свои)."""
    ids: list[int] | None = Field(default=None, min_length=1, max_length=100)
    all: bool = False

    @model_validator(mode="after")
    def _exactly_one(self) -> Self:
        if self.all == (self.ids is not None):
            raise ValueError("pass either ids or all=true")
        return self


class MarkReadOut(BaseModel):
    marked: int   # сколько уведомлений реально стало прочитанными
    unread: int   # сколько непрочитанных осталось
