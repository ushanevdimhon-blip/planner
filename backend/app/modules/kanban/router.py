from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from starlette.requests import Request

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.permissions import Action, CurrentContext, can, get_effective_role, require_in
from app.modules.kanban import service
from app.modules.kanban.schemas import BoardOut, CardOut, MoveIn
from app.modules.tasks.models import Task

router = APIRouter(tags=["kanban"])

# Доска: участники команды, Куратор проекта, Организатор (как просмотр задач)
BoardReader = Annotated[CurrentContext, Depends(require_in(Action.TASK_VIEW, team_param="team_id"))]


async def _move_context(request: Request, user: CurrentUser, db: DbSession) -> CurrentContext:
    """team_id берём через задачу: чужая или несуществующая задача даёт 404."""
    task_id = int(request.path_params["task_id"])
    team_id = await db.scalar(select(Task.team_id).where(Task.id == task_id))
    if team_id is None:
        raise NotFoundError("task not found")
    role = await get_effective_role(db, user, team_id=team_id)
    if role is None:
        raise NotFoundError("task not found")
    if not can(role, Action.KANBAN_MOVE):
        raise PermissionDeniedError()
    return CurrentContext(user=user, role=role, team_id=team_id)


MoveContext = Annotated[CurrentContext, Depends(_move_context)]


@router.get("/teams/{team_id}/kanban", response_model=BoardOut)
async def get_board(team_id: int, _: BoardReader, db: DbSession):
    return await service.get_board(db, team_id)


@router.patch("/kanban/tasks/{task_id}/move", response_model=CardOut)
async def move_task(task_id: int, data: MoveIn, ctx: MoveContext, db: DbSession):
    card = await service.move_task(db, task_id, data.status, ctx.user.id, ctx.role)
    await db.commit()
    return card
