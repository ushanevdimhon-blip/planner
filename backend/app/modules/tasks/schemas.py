"""Pydantic-схемы для задач."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class TaskOut(BaseModel):
    """Схема ответа задачи."""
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
    start_date: str | None
    deadline: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)