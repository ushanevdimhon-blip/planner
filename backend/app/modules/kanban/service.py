from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.core.permissions import Role
from app.core.ws import emit_after_commit
from app.modules.kanban.schemas import (
    BoardOut, CardOut, ColumnOut, KanbanStatus, SprintBrief,
)
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.tasks.models import Task, TaskStatus
from app.modules.tasks.schemas import AssigneeOut
from app.modules.users.models import User

COLUMNS: list[tuple[TaskStatus, str]] = [
    (TaskStatus.PLANNED, "Запланировано"),
    (TaskStatus.IN_PROGRESS, "В работе"),
    (TaskStatus.IN_REVIEW, "На проверке"),
    (TaskStatus.DONE, "Готово"),
]

# Кто двигает ЛЮБУЮ карточку. Студент двигает только свои. Куратор и Организатор доску смотрят,
# но не двигают (чтобы разрешить, добавьте Role.CURATOR / Role.ORGANIZER).
MOVE_ANY_ROLES = {Role.TEAMLEAD}


def _card(task: Task, assignee: User | None) -> CardOut:
    return CardOut(
        id=task.id, name=task.name, status=task.status.value, priority=task.priority.value,
        deadline=task.deadline.date() if task.deadline else None, tags=task.tags,
        assignee=(AssigneeOut(id=assignee.id, last_name=assignee.last_name,
                              first_name=assignee.first_name, middle_name=assignee.middle_name)
                  if assignee else None),
    )


async def _active_sprint(db: AsyncSession, team_id: int) -> Sprint | None:
    return await db.scalar(
        select(Sprint).where(Sprint.team_id == team_id, Sprint.status == SprintStatus.ACTIVE)
    )


# ---------------------------------------------------------------- №68: доска

async def get_board(db: AsyncSession, team_id: int) -> BoardOut:
    sprint = await _active_sprint(db, team_id)
    by_status: dict[TaskStatus, list[CardOut]] = {s: [] for s, _ in COLUMNS}

    if sprint is not None:
        rows = await db.execute(
            select(Task, User).outerjoin(User, User.id == Task.assignee_id)
            .where(Task.sprint_id == sprint.id, Task.status.in_(list(by_status)))
            .order_by(Task.id)
        )
        for task, assignee in rows.all():
            by_status[task.status].append(_card(task, assignee))

    return BoardOut(
        sprint=(SprintBrief(id=sprint.id, name=sprint.name,
                            start_date=sprint.start_date, end_date=sprint.end_date)
                if sprint else None),
        columns=[ColumnOut(status=s.value, title=title, tasks=by_status[s]) for s, title in COLUMNS],
    )


# ---------------------------------------------------------------- №69: перемещение

async def move_task(db: AsyncSession, task_id: int, target: KanbanStatus,
                    user_id: int, role: Role) -> CardOut:
    # Блокировка строки: два одновременных перемещения одной карточки выстраиваются в очередь
    task = await db.scalar(
        select(Task).where(Task.id == task_id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if task is None:
        raise NotFoundError("task not found")

    if role not in MOVE_ANY_ROLES and not (role is Role.STUDENT and task.assignee_id == user_id):
        raise PermissionDeniedError("only teamlead or the assignee can move the card")

    sprint = await db.get(Sprint, task.sprint_id) if task.sprint_id else None
    if sprint is None or sprint.status != SprintStatus.ACTIVE:
        raise ConflictError("task is not in an active sprint")

    assignee = await db.get(User, task.assignee_id) if task.assignee_id else None
    new_status = TaskStatus(target.value)
    old_status = task.status
    if new_status == old_status:  # идемпотентно: ни записи, ни события
        return _card(task, assignee)

    task.status = new_status
    await db.flush()

    card = _card(task, assignee)
    emit_after_commit(db, f"team:{task.team_id}", "task.moved", {
        "task": card.model_dump(mode="json"),
        "from": old_status.value, "to": new_status.value,
        "sprint_id": sprint.id, "actor_id": user_id,   # клиент-автор по actor_id не применяет событие повторно
    })
    return card
