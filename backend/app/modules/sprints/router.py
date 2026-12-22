"""API endpoints для спринтов (задачи №65-67)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from starlette.requests import Request

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.permissions import (
    Action, CurrentContext, can, get_effective_role, require_in,
)
from app.modules.sprints import service
from app.modules.sprints.models import Sprint
from app.modules.sprints.schemas import (
    SprintCloseIn, SprintCreate, SprintOut, SprintTasksMoveIn,
)

router = APIRouter(tags=["sprints"])


# ─── Зависимости через team_id в URL ───
SprintCreator = Annotated[
    CurrentContext, Depends(require_in(Action.SPRINT_CREATE, team_param="team_id"))
]
SprintViewer = Annotated[
    CurrentContext, Depends(require_in(Action.SPRINT_VIEW, team_param="team_id"))
]


# ─── Зависимости через sprint_id (team_id в URL нет) ───
async def _team_of_sprint(db, sprint_id: int) -> int:
    team_id = await db.scalar(select(Sprint.team_id).where(Sprint.id == sprint_id))
    if team_id is None:
        raise NotFoundError("sprint not found")
    return team_id


def _require_via(action: Action, param: str):
    """Фабрика: находит team_id через sprint_id, проверяет действие."""
    async def dep(request: Request, user: CurrentUser, db: DbSession) -> CurrentContext:
        sprint_id = int(request.path_params[param])
        team_id = await _team_of_sprint(db, sprint_id)
        role = await get_effective_role(db, user, team_id=team_id)
        if role is None:
            raise NotFoundError()
        if not can(role, action):
            raise PermissionDeniedError()
        return CurrentContext(user=user, role=role, team_id=team_id)
    return dep


SprintMover = Annotated[
    CurrentContext, Depends(_require_via(Action.SPRINT_MOVE_TASK, "sprint_id"))
]
SprintCloser = Annotated[
    CurrentContext, Depends(_require_via(Action.SPRINT_CLOSE, "sprint_id"))
]


# ═════════════════════════════════════════════════════════════
# №65 Создание и текущий спринт
# ═════════════════════════════════════════════════════════════

@router.post(
    "/teams/{team_id}/sprints",
    response_model=SprintOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_sprint(team_id: int, data: SprintCreate, _: SprintCreator, db: DbSession):
    """Создать спринт (Тимлид/Куратор/Организатор). Длительность по умолчанию — 7 дней."""
    sprint = await service.create_sprint(db, team_id, data)
    await db.commit()
    return sprint


@router.get("/teams/{team_id}/sprints/current", response_model=SprintOut)
async def get_current_sprint(team_id: int, _: SprintViewer, db: DbSession):
    """Текущий активный спринт команды. 404, если нет активного."""
    return await service.get_current_sprint(db, team_id)


# ═════════════════════════════════════════════════════════════
# №66 Перенос задач
# ═════════════════════════════════════════════════════════════

@router.post("/sprints/{sprint_id}/tasks", status_code=status.HTTP_204_NO_CONTENT)
async def move_tasks_to_sprint(
    sprint_id: int, data: SprintTasksMoveIn, ctx: SprintMover, db: DbSession
):
    """Пакетный перенос задач в активный спринт. NEW → PLANNED."""
    await service.move_tasks_to_sprint(db, sprint_id, ctx.team_id, data.task_ids, ctx.user.id)
    await db.commit()


@router.delete("/sprints/{sprint_id}/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_task_from_sprint(
    sprint_id: int, task_id: int, ctx: SprintMover, db: DbSession
):
    """Убрать задачу из спринта в бэклог. PLANNED → NEW."""
    await service.remove_task_from_sprint(db, sprint_id, ctx.team_id, task_id)
    await db.commit()


# ═════════════════════════════════════════════════════════════
# №67 Закрытие спринта
# ═════════════════════════════════════════════════════════════

@router.post("/sprints/{sprint_id}/close", response_model=SprintOut)
async def close_sprint(
    sprint_id: int, data: SprintCloseIn, ctx: SprintCloser, db: DbSession
):
    """Закрыть спринт со стратегией (Тимлид/Куратор). Атомарно."""
    sprint = await db.get(Sprint, sprint_id)
    if sprint is None or sprint.team_id != ctx.team_id:
        raise NotFoundError("sprint not found")
    sprint = await service.close_sprint(db, sprint, data.strategy)
    await db.commit()
    return sprint