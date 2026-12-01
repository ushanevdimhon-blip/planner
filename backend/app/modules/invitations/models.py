from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class Invitation(Base):
    """Ссылка-приглашение в команду: одна на команду, действует 7 дней."""
    __tablename__ = "invitations"
    __table_args__ = (
        # Не более одной неотозванной ссылки на команду. Просроченную ссылку
        # перед выпуском новой нужно отозвать (revoked_at), иначе индекс не даст вставить новую.
        Index(
            "uq_invitations_team_active", "team_id",
            unique=True, postgresql_where=text("revoked_at IS NULL"),
        ),
        # CHECK (revoked_at IS NULL OR expires_at < NOW()) удалён: он запрещал отзывать
        # действующую ссылку, а перевыпуск именно это и делает. «Активна» определяется
        # запросом: revoked_at IS NULL AND expires_at > now().
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    team_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("teams.id", ondelete="CASCADE"),
        nullable=False, comment="ID команды",
    )
    token: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False, comment="Уникальный токен ссылки"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False, comment="Дата создания"
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, comment="Срок действия (создание + 7 дней)"
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, comment="Дата отзыва ссылки"
    )

    team: Mapped["Team"] = relationship("Team", back_populates="invitations")

    def __repr__(self) -> str:
        return f"<Invitation team={self.team_id} revoked={self.revoked_at is not None}>"