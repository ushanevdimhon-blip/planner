"""Бизнес-логика для эпиков, задач и подзадач."""

import logging
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.core.permissions import Role
from app.modules.tasks.models import Epic, Subtask, Task, TaskPriority, TaskStatus
from app.modules.tasks.schemas import (
    EpicCreate, EpicUpdate, TaskCreate, TaskPatch,
    SubtaskCreate, SubtaskUpdate,
)
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import User
from app.core.permissions import Role, can, Action

from app.core import events
from app.core.events import TaskAssigned

logger = logging.getLogger(__name__)

# Поля, которые меняет только Тимлид
BUSINESS_FIELDS = {"name", "description", "start_date", "deadline",
                   "assignee_id", "priority", "tags"}
# Поле, которое меняет только ответственный
MATERIAL_FIELDS = {"material_links"}


async def _lock_team(db, team_id: int) -> Team:
    team = await db.scalar(
        select(Team).where(Team.id == team_id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if team is None:
        raise NotFoundError("team not found")
    return team


async def _team_member_ids(db, team_id: int) -> set[int]:
    rows = await db.scalars(select(TeamMember.user_id).where(TeamMember.team_id == team_id))
    return set(rows.all())


# ─── Epic ───

async def create_epic(db, team_id: int, data: EpicCreate) -> Epic:
    await _lock_team(db, team_id)
    epic = Epic(team_id=team_id, name=data.name)
    db.add(epic)
    await db.flush()
    return epic


async def list_epics(db, team_id: int) -> list[Epic]:
    rows = await db.scalars(
        select(Epic).where(Epic.team_id == team_id).order_by(Epic.id)
    )
    return list(rows.all())


async def get_epic(db, epic_id: int) -> Epic:
    epic = await db.get(Epic, epic_id)
    if epic is None:
        raise NotFoundError("epic not found")
    return epic


async def update_epic(db, epic: Epic, data: EpicUpdate) -> Epic:
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(epic, key, value)
    await db.flush()
    return epic


# ─── Task ───

async def create_task(db, team_id: int, data: TaskCreate, assigner_id: int) -> Task:
    team = await _lock_team(db, team_id)

    # Epic обязателен и принадлежит этой команде
    epic = await db.get(Epic, data.epic_id)
    if epic is None or epic.team_id != team_id:
        raise NotFoundError("epic not found in this team")

    # Ровно один ответственный — из состава команды
    if data.assignee_id not in await _team_member_ids(db, team_id):
        raise NotFoundError("assignee is not a member of the team")

    task = Task(
        team_id=team_id,
        epic_id=data.epic_id,
        name=data.name,
        description=data.description,
        assignee_id=data.assignee_id,
        assigner_id=assigner_id,
        priority=TaskPriority(data.priority),
        tags=data.tags,
        start_date=data.start_date,
        deadline=data.deadline,
        status=TaskStatus.NEW,
        sprint_id=None,  # создаётся строго в бэклоге
    )
    db.add(task)
    await db.flush()
    
    await events.publish(db, TaskAssigned(
        task_id=task.id,
        task_name=task.name,
        assignee_id=task.assignee_id,
        protocol_id=None,  # задача создана напрямую, не из протокола
    ))
    
    return task


async def get_task(db, task_id: int) -> Task:
    task = await db.get(Task, task_id)
    if task is None:
        raise NotFoundError("task not found")
    return task


async def update_task(db, task: Task, data: TaskPatch, user_id: int, role: Role) -> Task:
    update_data = data.model_dump(exclude_unset=True)
    if not update_data:
        raise NotFoundError("task not found")

    business_keys = set(update_data) & BUSINESS_FIELDS
    material_keys = set(update_data) & MATERIAL_FIELDS

    if business_keys and not can(role, Action.TASK_WRITE):
        raise PermissionDeniedError("only teamlead can edit task fields")
    if material_keys and user_id != task.assignee_id:
        raise PermissionDeniedError("only assignee can edit material links")

    # Смена ответственного — блокируем команду и проверяем состав
    old_assignee_id = task.assignee_id 
    if "assignee_id" in update_data:
        team = await _lock_team(db, task.team_id)
        if update_data["assignee_id"] not in await _team_member_ids(db, task.team_id):
            raise NotFoundError("assignee is not a member of the team")

    for key, value in update_data.items():
        if key == "priority":
            setattr(task, key, TaskPriority(value))
        else:
            setattr(task, key, value)
    await db.flush()
    
    if "assignee_id" in update_data and task.assignee_id != old_assignee_id:
        await events.publish(db, TaskAssigned(
            task_id=task.id,
            task_name=task.name,
            assignee_id=task.assignee_id,
            protocol_id=task.protocol_id,
        ))
    
    return task


async def close_task(db, task: Task, user_id: int) -> Task:
    """Закрыть может только ответственный (доступ к задаче уже проверен через TASK_VIEW)."""
    if user_id != task.assignee_id:
        raise PermissionDeniedError("only assignee can close the task")
    task.status = TaskStatus.DONE
    await db.flush()
    return task


# ─── Backlog ───

async def get_backlog(db, team_id: int) -> list[dict]:
    """Эпики команды с вложенными задачами (в порядке создания)."""
    epics = (await db.scalars(
        select(Epic).where(Epic.team_id == team_id).order_by(Epic.id)
    )).all()

    # Все задачи команды + ФИО ответственных одним запросом (без N+1)
    rows = await db.execute(
        select(Task, User.last_name, User.first_name, User.middle_name)
        .outerjoin(User, User.id == Task.assignee_id)
        .where(Task.team_id == team_id)
        .order_by(Task.id)
    )
    tasks_by_epic: dict[int, list] = {e.id: [] for e in epics}
    for task, ln, fn, mn in rows.all():
        entry = {
            "id": task.id, "name": task.name,
            "assignee": ({"id": task.assignee_id, "last_name": ln,
                          "first_name": fn, "middle_name": mn}
                         if task.assignee_id else None),
            "deadline": task.deadline, "priority": task.priority.value,
            "status": task.status.value, "tags": task.tags,
        }
        tasks_by_epic.setdefault(task.epic_id, []).append(entry)

    return [
        {"id": e.id, "name": e.name, "tasks": tasks_by_epic.get(e.id, [])}
        for e in epics
    ]


# ─── Subtask ───

async def create_subtask(db, task_id: int, data: SubtaskCreate) -> Subtask:
    task = await get_task(db, task_id)
    st = Subtask(task_id=task.id, name=data.name, is_done=False)
    db.add(st)
    await db.flush()
    return st


async def get_subtask(db, subtask_id: int) -> Subtask:
    st = await db.get(Subtask, subtask_id)
    if st is None:
        raise NotFoundError("subtask not found")
    return st


async def update_subtask_text(db, subtask: Subtask, data: SubtaskUpdate) -> Subtask:
    subtask.name = data.name
    await db.flush()
    return subtask


async def toggle_subtask_done(db, subtask: Subtask, is_done: bool) -> Subtask:
    subtask.is_done = is_done
    await db.flush()
    return subtask


async def get_subtasks(db, task_id: int) -> list[Subtask]:
    rows = await db.scalars(
        select(Subtask).where(Subtask.task_id == task_id).order_by(Subtask.id)
    )
    return list(rows.all())