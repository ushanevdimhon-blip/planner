"""Pydantic схемы для API проектов."""

from datetime import date, datetime
from pydantic import BaseModel, Field


class ProjectCreateIn(BaseModel):
    """Схема создания проекта."""
    name: str = Field(min_length=1, max_length=150, description="Название проекта")
    description: str | None = Field(default=None, description="Описание")
    start_date: date = Field(description="Дата начала")
    end_date: date = Field(description="Дата окончания")
    goal: str | None = Field(default=None, description="Цель проекта")
    curator_id: int | None = Field(default=None, description="ID куратора")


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

    class Config:
        from_attributes = True


class ProjectPatchIn(BaseModel):
    """Схема редактирования проекта (все поля опциональны)."""
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    goal: str | None = None
    curator_id: int | None = None


class CuratorOut(BaseModel):
    """Схема куратора для выпадающего списка."""
    id: int
    last_name: str
    first_name: str
    middle_name: str | None

    class Config:
        from_attributes = True