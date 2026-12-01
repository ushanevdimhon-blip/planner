"""Модели протоколов собраний: Protocol и ProtocolParticipant."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, PrimaryKeyConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Protocol(Base):
    """Протокол собрания команды."""
    __tablename__ = "protocols"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    team_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID команды",
    )
    topic: Mapped[str] = mapped_column(
        String(200), nullable=False, comment="Тема собрания"
    )
    meeting_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="Дата и время собрания"
    )
    current_issues: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Текущие вопросы"
    )
    conclusions: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Выводы"
    )
    decisions: Mapped[str | None] = mapped_column(
        Text, nullable=True, comment="Решения"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Связи
    team: Mapped["Team"] = relationship("Team")
    participants: Mapped[list["ProtocolParticipant"]] = relationship(
        back_populates="protocol", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Protocol {self.topic} ({self.meeting_date})>"


class ProtocolParticipant(Base):
    """Участник протокола (связь пользователь ↔ протокол)."""
    __tablename__ = "protocol_participants"
    __table_args__ = (
        PrimaryKeyConstraint("user_id", "protocol_id", name="pk_protocol_participants"),
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID пользователя",
    )
    protocol_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("protocols.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID протокола",
    )

    # Связи
    user: Mapped["User"] = relationship("User")
    protocol: Mapped["Protocol"] = relationship(
        back_populates="participants"
    )

    def __repr__(self) -> str:
        return f"<ProtocolParticipant user={self.user_id} protocol={self.protocol_id}>"