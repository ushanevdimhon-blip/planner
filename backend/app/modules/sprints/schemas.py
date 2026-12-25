"""Pydantic-схемы для спринтов."""

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class SprintStrategy(str, Enum):
    """Стратегия закрытия спринта."""
    BACKLOG = "backlog"   # незакрытые → в бэклог (NEW)
    NEXT    = "next"      # незакрытые → в следующий спринт (PLANNED)


class SprintCreate(BaseModel):
    """Создание спринта. Длительность по умолчанию — 7 дней."""
    name: str = Field(min_length=1, max_length=100, description="Название спринта")
    start_date: date | None = Field(default=None, description="Дата начала (по умолчанию — сегодня)")
    end_date: date | None = Field(default=None, description="Дата окончания (по умолчанию — start + 7 дней)")
    description: str | None = None

    model_config = ConfigDict(from_attributes=True)


class SprintOut(BaseModel):
    id: int
    team_id: int
    name: str
    description: str | None
    start_date: date
    end_date: date
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SprintTasksMoveIn(BaseModel):
    """Пакетный перенос задач в спринт."""
    task_ids: list[int] = Field(min_length=1, description="ID задач для переноса")
    model_config = ConfigDict(from_attributes=True)


class SprintCloseIn(BaseModel):
    """Закрытие спринта со стратегией."""
    strategy: SprintStrategy = SprintStrategy.BACKLOG
    model_config = ConfigDict(from_attributes=True)