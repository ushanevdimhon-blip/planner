"""Pydantic-схемы для задач, эпиков и подзадач."""

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _clean(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("must not be blank")
    return v


# ─── Epic ───

class EpicCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    _strip = field_validator("name")(_clean)
    model_config = ConfigDict(from_attributes=True)


class EpicUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    @field_validator("name")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean(v)
    @model_validator(mode="after")
    def _not_empty(self):
        if self.name is None:
            raise ValueError("nothing to update")
        return self
    model_config = ConfigDict(from_attributes=True)


class EpicOut(BaseModel):
    id: int
    team_id: int
    name: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ─── Task (создание / карточка / список) ───

class TaskCreate(BaseModel):
    epic_id: int = Field(description="Большая задача обязательна")
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    assignee_id: int = Field(description="Ровно один ответственный из команды")
    priority: str = Field(default="medium", pattern="^(low|medium|high)$")
    tags: str | None = None
    start_date: date | None = None
    deadline: date | None = None

    _strip_name = field_validator("name")(_clean)
    model_config = ConfigDict(from_attributes=True)


class TaskPatch(BaseModel):
    """PATCH задачи. Поля разделены по правам в сервисе."""
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    start_date: date | None = None
    deadline: date | None = None
    assignee_id: int | None = None
    priority: str | None = Field(default=None, pattern="^(low|medium|high)$")
    tags: str | None = None
    material_links: str | None = None

    @field_validator("name")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean(v)

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("nothing to update")
        # Обязательные поля: null нельзя (очистка запрещена)
        for f in ("name", "priority", "assignee_id"):
            if f in self.model_fields_set and getattr(self, f) is None:
                raise ValueError(f"{f} cannot be null")
        return self
    model_config = ConfigDict(from_attributes=True)


class AssigneeOut(BaseModel):
    id: int
    last_name: str
    first_name: str
    middle_name: str | None
    model_config = ConfigDict(from_attributes=True)


# ─── Subtask (должен идти ДО TaskDetailOut!) ───

class SubtaskOut(BaseModel):
    id: int
    name: str
    is_done: bool
    model_config = ConfigDict(from_attributes=True)


class SubtaskCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    _strip = field_validator("name")(_clean)
    model_config = ConfigDict(from_attributes=True)


class SubtaskUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    @field_validator("name")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean(v)
    @model_validator(mode="after")
    def _not_empty(self):
        if self.name is None:
            raise ValueError("nothing to update")
        return self
    model_config = ConfigDict(from_attributes=True)


class SubtaskDoneIn(BaseModel):
    is_done: bool
    model_config = ConfigDict(from_attributes=True)


# ─── TaskOut и TaskDetailOut (теперь видят SubtaskOut) ───

class TaskOut(BaseModel):
    """Базовая схема задачи (используется и в protocols)."""
    id: int
    team_id: int
    epic_id: int | None
    sprint_id: int | None
    protocol_id: int | None
    assigner_id: int | None
    assignee_id: int | None
    name: str
    description: str | None
    status: str
    priority: str
    tags: str | None
    material_links: str | None
    start_date: date | None
    # deadline хранится как DateTime (полночь), схема принимает date
    deadline: date | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TaskDetailOut(TaskOut):
    """Карточка: с подзадачами и ФИО ответственного."""
    assignee: AssigneeOut | None
    subtasks: list[SubtaskOut]
    model_config = ConfigDict(from_attributes=True)


# ─── Backlog (группировка) ───

class BacklogTaskOut(BaseModel):
    id: int
    name: str
    assignee: AssigneeOut | None
    deadline: date | None
    priority: str
    status: str
    tags: str | None
    model_config = ConfigDict(from_attributes=True)


class BacklogEpicOut(BaseModel):
    id: int
    name: str
    tasks: list[BacklogTaskOut]
    model_config = ConfigDict(from_attributes=True)