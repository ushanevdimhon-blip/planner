"""Pydantic-схемы для API проектов."""

from datetime import date
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _clean_name(v: str) -> str:
    """Убирает пробелы по краям, пустое имя → ошибка."""
    v = v.strip()
    if not v:
        raise ValueError("name must not be blank")
    return v


class ProjectCreateIn(BaseModel):
    """Схема создания проекта."""
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    start_date: date
    end_date: date
    goal: str | None = None
    curator_id: int | None = None

    _strip_name = field_validator("name")(_clean_name)

    @model_validator(mode="after")
    def _check_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be >= start_date")
        return self

    model_config = ConfigDict(from_attributes=True)


class ProjectOut(BaseModel):
    """Схема ответа проекта."""
    id: int
    name: str
    description: str | None
    start_date: date
    end_date: date
    goal: str | None
    organizer_id: int
    curator_id: int | None
    my_role: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ProjectPatchIn(BaseModel):
    """Схема редактирования проекта (все поля опциональны)."""
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    goal: str | None = None
    curator_id: int | None = None

    @field_validator("name")
    @classmethod
    def _strip(cls, v):
        return None if v is None else _clean_name(v)

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.model_fields_set:
            raise ValueError("nothing to update")
        return self

    model_config = ConfigDict(from_attributes=True)


class CuratorOut(BaseModel):
    """Схема куратора для выпадающего списка."""
    id: int
    last_name: str
    first_name: str
    middle_name: str | None

    model_config = ConfigDict(from_attributes=True)