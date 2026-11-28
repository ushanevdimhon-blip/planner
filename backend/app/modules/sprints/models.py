"""Модель спринта."""

import enum
from datetime import date, datetime

import sqlalchemy as sa
from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class SprintStatus(str, enum.Enum):
    """Статусы спринта."""
    ACTIVE = "active"
    CLOSED = "closed"


class Sprint(Base):
    """Спринт — фиксированный временной интервал для работы команды."""
    __tablename__ = "sprints"
    __table_args__ = (
        CheckConstraint(
            "end_date >= start_date",
            name="ck_sprints_end_after_start",
        ),
        Index(
            "uq_sprints_team_active",
            "team_id",
            unique=True,
            postgresql_where=sa.text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    team_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID команды",
    )
    name: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Название спринта"
    )
    description: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Описание"
    )
    start_date: Mapped[date] = mapped_column(
        Date, nullable=False, comment="Дата начала"
    )
    end_date: Mapped[date] = mapped_column(
        Date, nullable=False, comment="Дата окончания"
    )
    status: Mapped[SprintStatus] = mapped_column(
        SAEnum(SprintStatus, native_enum=False, length=20),
        default=SprintStatus.ACTIVE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Связи
    team: Mapped["Team"] = relationship("Team")
    tasks: Mapped[list["Task"]] = relationship(
        "Task", back_populates="sprint"
    )

    def __repr__(self) -> str:
        return f"<Sprint {self.name} [{self.status.value}]>"