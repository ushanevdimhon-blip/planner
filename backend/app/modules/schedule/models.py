"""Модель расписания (свободное время пользователя)."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Schedule(Base):
    """Запись о свободном времени пользователя (1 час)."""
    __tablename__ = "schedules"
    __table_args__ = (
        # Пара (пользователь, время_начала) уникальна
        UniqueConstraint(
            "user_id", "start_time",
            name="uq_schedules_user_start",
        ),
        # Время начала кратно часу (минуты = 0)
        CheckConstraint(
            "EXTRACT(MINUTE FROM start_time) = 0",
            name="ck_schedules_start_on_hour",
        ),
        # Длительность ровно 1 час
        CheckConstraint(
            "end_time = start_time + INTERVAL '1 hour'",
            name="ck_schedules_one_hour_duration",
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
    start_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="Время начала (кратно часу)"
    )
    end_time: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="Время окончания (начало + 1 час)"
    )

    # Связи
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<Schedule user={self.user_id} {self.start_time}-{self.end_time}>"