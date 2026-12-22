from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.modules.tasks.schemas import AssigneeOut


class KanbanStatus(str, Enum):
    """Колонки доски. «Новая» (бэклог) на доске не бывает: возврат в бэклог делается через спринт."""
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"


class CardOut(BaseModel):
    id: int
    name: str
    status: str
    priority: str
    deadline: date | None
    tags: str | None
    assignee: AssigneeOut | None
    model_config = ConfigDict(from_attributes=True)


class ColumnOut(BaseModel):
    status: str
    title: str
    tasks: list[CardOut]


class SprintBrief(BaseModel):
    id: int
    name: str
    start_date: date
    end_date: date


class BoardOut(BaseModel):
    sprint: SprintBrief | None   # None: у команды нет активного спринта
    columns: list[ColumnOut]     # всегда четыре колонки в порядке жизненного цикла


class MoveIn(BaseModel):
    status: KanbanStatus
