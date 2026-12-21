"""Pydantic-схемы для API протоколов собраний."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _naive(v: datetime | None) -> datetime | None:
    """Время без часового пояса: Z/+05:00 отбрасываем, часы и минуты не пересчитываем."""
    return v.replace(tzinfo=None) if v is not None and v.tzinfo else v

def _clean_topic(v: str) -> str:
    """Убирает пробелы по краям, пустая тема → ошибка."""
    v = v.strip()
    if not v:
        raise ValueError("topic must not be blank")
    return v

def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("name must not be blank")
    return v


class ProtocolCreate(BaseModel):
    """Схема создания протокола."""
    topic: str = Field(min_length=1, max_length=200, description="Тема собрания")
    meeting_date: datetime = Field(description="Дата и время собрания")
    participant_ids: list[int] = Field(
        default_factory=list,
        description="ID участников (из состава команды)",
    )

    _strip_topic = field_validator("topic")(_clean_topic)

    _naive_date = field_validator("meeting_date")(_naive)

    model_config = ConfigDict(from_attributes=True)


class ProtocolUpdate(BaseModel):
    """Схема редактирования протокола (все поля опциональны)."""
    topic: str | None = Field(default=None, min_length=1, max_length=200)
    meeting_date: datetime | None = None
    current_issues: str | None = None
    conclusions: str | None = None
    decisions: str | None = None
    participant_ids: list[int] | None = None

    @field_validator("topic")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean_topic(v)

    _naive_date = field_validator("meeting_date")(_naive)

    model_config = ConfigDict(from_attributes=True)


class ProtocolParticipantOut(BaseModel):
    """Схема участника протокола."""
    user_id: int
    last_name: str
    first_name: str
    middle_name: str | None

    model_config = ConfigDict(from_attributes=True)


class ProtocolOut(BaseModel):
    """Схема ответа протокола (для списка)."""
    id: int
    team_id: int
    topic: str
    meeting_date: datetime
    current_issues: str | None
    conclusions: str | None
    decisions: str | None
    created_at: datetime
    participants_count: int
    tasks_count: int

    model_config = ConfigDict(from_attributes=True)


class ProtocolDetailOut(ProtocolOut):
    """Схема ответа протокола (карточка с участниками и задачами)."""
    participants: list[ProtocolParticipantOut]
    tasks: list[dict]  # id, name, status, assignee_id

    model_config = ConfigDict(from_attributes=True)


class TaskFromProtocolCreate(BaseModel):
    """Схема создания задачи из протокола."""
    name: str = Field(min_length=1, max_length=200, description="Название задачи")
    description: str | None = None
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")
    assignee_id: int | None = Field(default=None, description="ID исполнителя")

    _strip_name = field_validator("name")(_clean_name)  # ← ДОБАВИТЬ

    model_config = ConfigDict(from_attributes=True)