"""Модель уведомления."""

import enum
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import (
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)

from app.core.db import Base


class NotificationStatus(str, enum.Enum):
    """Статусы уведомления."""
    NEW = "new"
    READ = "read"


class Notification(Base):
    """Уведомление пользователя."""
    __tablename__ = "notifications"
    __table_args__ = (
        # Составной индекс для быстрого поиска непрочитанных
        Index(
            "ix_notifications_user_status_created",
            "user_id",
            "status",
            "created_at",
            unique=False,
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID пользователя",
    )
    text: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Текст уведомления"
    )
    status: Mapped[NotificationStatus] = mapped_column(
        SAEnum(NotificationStatus, native_enum=False, length=20),
        default=NotificationStatus.NEW,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    # Связи
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<Notification user={self.user_id} status={self.status.value}>"