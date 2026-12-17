"""API endpoints для эпиков, задач, бэклога и подзадач."""

from typing import Annotated
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from starlette.requests import Request

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.permissions import (
    Action, CurrentContext, can, get_effective_role, require_in,
)
from app.modules.tasks import service
from app.modules.tasks.models import Epic, Task, Subtask
from app.modules.tasks.schemas import (
    BacklogEpicOut, EpicCreate, EpicOut, EpicUpdate,
    SubtaskCreate, SubtaskDoneIn, SubtaskOut, SubtaskUpdate,
    TaskCreate, TaskDetailOut, TaskPatch, TaskOut,
)
from app.modules.users.models import User

router = APIRouter(tags=["tasks"])


# ─── Зависимости: контекст через team_id в URL ───
EpicWriter = Annotated[
    CurrentContext, Depends(require_in(Action.TASK_WRITE, team_param="team_id"))
]
EpicReader = Annotated[
    CurrentContext, Depends(require_in(Action.TASK_VIEW, team_param="team_id"))
]
TaskWriter = Annotated[
    CurrentContext, Depends(require_in(Action.TASK_WRITE, team_param="team_id"))
]
BacklogReader = Annotated[
    CurrentContext, Depends(require_in(Action.TASK_VIEW, team_param="team_id"))
]


# ─── Зависимости: контекст через task_id / subtask_id (team_id в URL нет) ───
async def _team_of_task(db, obj_id: int) -> int:
    team_id = await db.scalar(select(Task.team_id).where(Task.id == obj_id))
    if team_id is None:
        raise NotFoundError("task not found")
    return team_id


async def _team_of_subtask(db, obj_id: int) -> int:
    team_id = await db.scalar(
        select(Task.team_id).join(Subtask, Subtask.task_id == Task.id)
        .where(Subtask.id == obj_id)
    )
    if team_id is None:
        raise NotFoundError("subtask not found")
    return team_id

async def _team_of_epic(db, obj_id: int) -> int:
    from app.modules.tasks.models import Epic
    team_id = await db.scalar(select(Epic.team_id).where(Epic.id == obj_id))
    if team_id is None:
        raise NotFoundError("epic not found")
    return team_id

def _require_via(action: Action, param: str, resolver):
    """Фабрика: находит team_id через resolver, проверяет действие."""
    async def dep(request: Request, user: CurrentUser, db: DbSession) -> CurrentContext:
        obj_id = int(request.path_params[param])
        team_id = await resolver(db, obj_id)
        role = await get_effective_role(db, user, team_id=team_id)
        if role is None:
            raise NotFoundError()
        if not can(role, action):
            raise PermissionDeniedError()
        return CurrentContext(user=user, role=role, team_id=team_id)
    return dep


EpicByIdReader = Annotated[
    CurrentContext, Depends(_require_via(Action.TASK_VIEW, "epic_id", _team_of_epic))
]
EpicByIdWriter = Annotated[
    CurrentContext, Depends(_require_via(Action.TASK_WRITE, "epic_id", _team_of_epic))
]
TaskViewCtx = Annotated[
    CurrentContext, Depends(_require_via(Action.TASK_VIEW, "task_id", _team_of_task))
]
TaskEditCtx = Annotated[
    CurrentContext, Depends(_require_via(Action.TASK_VIEW, "task_id", _team_of_task))
]
SubtaskWriteCtx = Annotated[
    CurrentContext, Depends(_require_via(Action.TASK_WRITE, "subtask_id", _team_of_subtask))
]
SubtaskToggleCtx = Annotated[
    CurrentContext, Depends(_require_via(Action.SUBTASK_TOGGLE, "subtask_id", _team_of_subtask))
]


# ═════════════════════════════════════════════════════════════
# №51 Epic
# ═════════════════════════════════════════════════════════════

@router.post("/teams/{team_id}/epics", response_model=EpicOut,
             status_code=status.HTTP_201_CREATED)
async def create_epic(team_id: int, data: EpicCreate, _: EpicWriter, db: DbSession):
    epic = await service.create_epic(db, team_id, data)
    await db.commit()
    return epic


@router.get("/teams/{team_id}/epics", response_model=list[EpicOut])
async def list_epics(team_id: int, _: EpicReader, db: DbSession):
    return await service.list_epics(db, team_id)


@router.get("/epics/{epic_id}", response_model=EpicOut)
async def get_epic(epic_id: int, _: EpicByIdReader, db: DbSession):
    return await service.get_epic(db, epic_id)


@router.patch("/epics/{epic_id}", response_model=EpicOut)
async def update_epic(epic_id: int, data: EpicUpdate, _: EpicByIdWriter, db: DbSession):
    epic = await service.get_epic(db, epic_id)
    epic = await service.update_epic(db, epic, data)
    await db.commit()
    return epic


# ═════════════════════════════════════════════════════════════
# №52 Создание задачи + №54 карточка/правка + №56 close
# ═════════════════════════════════════════════════════════════

@router.post("/teams/{team_id}/tasks", response_model=TaskOut,
             status_code=status.HTTP_201_CREATED)
async def create_task(team_id: int, data: TaskCreate, ctx: TaskWriter, db: DbSession):
    task = await service.create_task(db, team_id, data, ctx.user.id)
    await db.commit()
    return task


@router.get("/tasks/{task_id}", response_model=TaskDetailOut)
async def get_task(task_id: int, ctx: TaskViewCtx, db: DbSession):
    task = await service.get_task(db, task_id)
    assignee = await db.get(User, task.assignee_id) if task.assignee_id else None
    subtasks = await service.get_subtasks(db, task_id)
    return TaskDetailOut(
        **TaskOut.model_validate(task).model_dump(),
        assignee=assignee,
        subtasks=subtasks,
    )


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def patch_task(task_id: int, data: TaskPatch, ctx: TaskEditCtx, db: DbSession):
    task = await service.get_task(db, task_id)
    task = await service.update_task(db, task, data, ctx.user.id, ctx.role)
    await db.commit()
    return task


@router.post("/tasks/{task_id}/close", response_model=TaskOut)
async def close_task(task_id: int, ctx: TaskViewCtx, db: DbSession):
    task = await service.get_task(db, task_id)
    task = await service.close_task(db, task, ctx.user.id)
    await db.commit()
    return task


# ═════════════════════════════════════════════════════════════
# №53 Backlog
# ═════════════════════════════════════════════════════════════

@router.get("/teams/{team_id}/backlog", response_model=list[BacklogEpicOut])
async def get_backlog(team_id: int, _: BacklogReader, db: DbSession):
    return await service.get_backlog(db, team_id)


# ═════════════════════════════════════════════════════════════
# №55 Подзадачи
# ═════════════════════════════════════════════════════════════

@router.post("/tasks/{task_id}/subtasks", response_model=SubtaskOut,
             status_code=status.HTTP_201_CREATED)
async def create_subtask(task_id: int, data: SubtaskCreate, ctx: TaskViewCtx, db: DbSession):
    if not can(ctx.role, Action.TASK_WRITE):
        raise PermissionDeniedError()
    st = await service.create_subtask(db, task_id, data)
    await db.commit()
    return st


@router.patch("/subtasks/{subtask_id}", response_model=SubtaskOut)
async def update_subtask(subtask_id: int, data: SubtaskUpdate,
                         ctx: SubtaskWriteCtx, db: DbSession):
    st = await service.get_subtask(db, subtask_id)
    st = await service.update_subtask_text(db, st, data)
    await db.commit()
    return st


@router.patch("/subtasks/{subtask_id}/done", response_model=SubtaskOut)
async def toggle_subtask(subtask_id: int, data: SubtaskDoneIn,
                         ctx: SubtaskToggleCtx, db: DbSession):
    st = await service.get_subtask(db, subtask_id)
    st = await service.toggle_subtask_done(db, st, data.is_done)
    await db.commit()
    return st