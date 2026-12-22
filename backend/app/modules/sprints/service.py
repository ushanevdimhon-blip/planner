"""Бизнес-логика спринтов (задачи №65-67)."""

import logging
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.sprints.schemas import SprintCreate, SprintStrategy
from app.modules.tasks.models import Task, TaskStatus
from app.modules.teams.models import Team

logger = logging.getLogger(__name__)

DEFAULT_SPRINT_DAYS = 7


# Создание и текущий спринт

async def create_sprint(db: AsyncSession, team_id: int, data: SprintCreate) -> Sprint:
    """Создаёт спринт. Нельзя создать второй активный."""
    team = await db.get(Team, team_id)
    if team is None:
        raise NotFoundError("team not found")

    # Явная проверка: нет ли уже активного спринта
    existing = await db.scalar(
        select(Sprint.id).where(
            Sprint.team_id == team_id,
            Sprint.status == SprintStatus.ACTIVE,
        )
    )
    if existing is not None:
        raise ConflictError("team already has an active sprint")

    start = data.start_date or date.today()
    end = data.end_date or (start + timedelta(days=DEFAULT_SPRINT_DAYS))
    if end < start:
        raise ConflictError("end_date must be >= start_date")

    sprint = Sprint(
        team_id=team_id,
        name=data.name,
        description=data.description,
        start_date=start,
        end_date=end,
        status=SprintStatus.ACTIVE,
    )
    db.add(sprint)
    try:
        await db.flush()
    except IntegrityError:
        # Страховка на случай гонки (два параллельных create)
        raise ConflictError("team already has an active sprint")
    return sprint


async def get_current_sprint(db: AsyncSession, team_id: int) -> Sprint:
    """Возвращает активный спринт команды. 404, если нет."""
    sprint = await db.scalar(
        select(Sprint).where(
            Sprint.team_id == team_id,
            Sprint.status == SprintStatus.ACTIVE,
        )
    )
    if sprint is None:
        raise NotFoundError("no active sprint")
    return sprint


# Перенос задач в спринт / возврат в бэклог

async def _get_active_sprint_of_team(db, sprint_id: int, team_id: int) -> Sprint:
    """Спринт должен существовать, быть активным и принадлежать команде."""
    sprint = await db.get(Sprint, sprint_id)
    if sprint is None or sprint.team_id != team_id:
        raise NotFoundError("sprint not found")
    if sprint.status != SprintStatus.ACTIVE:
        raise ConflictError("cannot move tasks in a closed sprint")
    return sprint


async def move_tasks_to_sprint(
    db: AsyncSession, sprint_id: int, team_id: int, task_ids: list[int]
) -> list[Task]:
    """Пакетный перенос задач в активный спринт. NEW -> PLANNED (CHECK-ограничение)."""
    sprint = await _get_active_sprint_of_team(db, sprint_id, team_id)

    tasks = (await db.scalars(
        select(Task).where(
            Task.id.in_(task_ids),
            Task.team_id == team_id,
        )
    )).all()

    found_ids = {t.id for t in tasks}
    missing = set(task_ids) - found_ids
    if missing:
        raise NotFoundError(f"tasks {missing} not found in this team")

    for task in tasks:
        if task.status == TaskStatus.DONE:
            raise ConflictError(f"task {task.id} is already done")
        task.sprint_id = sprint_id
        # CHECK ck_tasks_new_without_sprint: NEW не может быть в спринте
        if task.status == TaskStatus.NEW:
            task.status = TaskStatus.PLANNED

    await db.flush()

    from app.core.events import publish, TasksMovedToSprint
    await publish(db, TasksMovedToSprint(
        sprint_id=sprint_id,
        team_id=team_id,
        sprint_name=sprint.name,
        participant_ids=tuple(t.assignee_id for t in tasks),
        tasks_ids=tuple(t.id for t in tasks),
        tasks_names=tuple(t.name for t in tasks),
    ))

    return list(tasks)


async def remove_task_from_sprint(
    db: AsyncSession, sprint_id: int, team_id: int, task_id: int
) -> Task:
    """Убрать задачу из спринта в бэклог. PLANNED -> NEW."""
    await _get_active_sprint_of_team(db, sprint_id, team_id)

    task = await db.get(Task, task_id)
    if task is None or task.team_id != team_id or task.sprint_id != sprint_id:
        raise NotFoundError("task not in this sprint")

    if task.status == TaskStatus.DONE:
        raise ConflictError("cannot remove a done task from sprint")

    task.sprint_id = None
    task.status = TaskStatus.NEW
    await db.flush()
    return task


#Закрытие спринта (атомарно, две стратегии)

async def close_sprint(
    db: AsyncSession, sprint: Sprint, strategy: SprintStrategy
) -> Sprint:
    """Закрывает спринт. Всё в одной транзакции (commit в роутере).

    - DONE задачи остаются в закрытом спринте
    - незакрытые: BACKLOG -> в бэклог (NEW), NEXT -> в следующий (PLANNED)
    - если следующего нет и strategy=next -> создаётся новый на 7 дней
    """
    if sprint.status == SprintStatus.CLOSED:
        raise ConflictError("sprint already closed")

    open_tasks = (await db.scalars(
        select(Task).where(
            Task.sprint_id == sprint.id,
            Task.status != TaskStatus.DONE.value,
        )
    )).all()

    if strategy == SprintStrategy.BACKLOG:
        for task in open_tasks:
            task.sprint_id = None
            task.status = TaskStatus.NEW
    else:  # NEXT
        target = await _ensure_next_sprint(db, sprint)
        for task in open_tasks:
            task.sprint_id = target.id
            task.status = TaskStatus.PLANNED

    sprint.status = SprintStatus.CLOSED
    await db.flush()
    return sprint


async def _ensure_next_sprint(db: AsyncSession, current: Sprint) -> Sprint:
    """Возвращает активный спринт команды; если нет — создаёт новый на 7 дней."""
    existing = await db.scalar(
        select(Sprint).where(
            Sprint.team_id == current.team_id,
            Sprint.status == SprintStatus.ACTIVE,
            Sprint.id != current.id,
        )
    )
    if existing is not None:
        return existing

    # Новый спринт начинается с конца текущего
    start = current.end_date
    sprint = Sprint(
        team_id=current.team_id,
        name=f"Sprint {start.isoformat()}",
        start_date=start,
        end_date=start + timedelta(days=DEFAULT_SPRINT_DAYS),
        status=SprintStatus.ACTIVE,
    )
    db.add(sprint)
    await db.flush()
    return sprint