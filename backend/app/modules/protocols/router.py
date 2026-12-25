"""API endpoints для протоколов собраний."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from starlette.requests import Request

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.permissions import (
    Action,
    CurrentContext,
    can,
    get_effective_role,
    require_in,
)
from app.modules.protocols import service
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.protocols.schemas import (
    ProtocolCreate,
    ProtocolDetailOut,
    ProtocolOut,
    ProtocolParticipantOut,
    ProtocolUpdate,
    TaskFromProtocolCreate,
)
from app.modules.tasks.models import Task
from app.modules.tasks.schemas import TaskOut

router = APIRouter(tags=["protocols"])


# ─────────────────────────────────────────────────────────────
# Зависимости
# ─────────────────────────────────────────────────────────────

# Запись: только Тимлид (PROTOCOL_WRITE в MATRIX = {TEAMLEAD})
ProtocolWriter = Annotated[
    CurrentContext, Depends(require_in(Action.PROTOCOL_WRITE, team_param="team_id"))
]

# Чтение: все участники команды (PROTOCOL_VIEW в MATRIX = _TEAM)
ProtocolReader = Annotated[
    CurrentContext, Depends(require_in(Action.PROTOCOL_VIEW, team_param="team_id"))
]


async def _protocol_by_id_context(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> CurrentContext:
    """Находит team_id через protocol_id и проверяет права на запись."""
    protocol_id = int(request.path_params["protocol_id"])
    team_id = await db.scalar(
        select(Protocol.team_id).where(Protocol.id == protocol_id)
    )
    if team_id is None:
        raise NotFoundError("protocol not found")
    role = await get_effective_role(db, user, team_id=team_id)
    if role is None:
        raise NotFoundError()
    if not can(role, Action.PROTOCOL_WRITE):
        raise PermissionDeniedError()
    return CurrentContext(user=user, role=role, team_id=team_id)


async def _protocol_by_id_reader_context(
    request: Request,
    user: CurrentUser,
    db: DbSession,
) -> CurrentContext:
    """Находит team_id через protocol_id и проверяет права на чтение."""
    protocol_id = int(request.path_params["protocol_id"])
    team_id = await db.scalar(
        select(Protocol.team_id).where(Protocol.id == protocol_id)
    )
    if team_id is None:
        raise NotFoundError("protocol not found")
    role = await get_effective_role(db, user, team_id=team_id)
    if role is None:
        raise NotFoundError()
    if not can(role, Action.PROTOCOL_VIEW):
        raise PermissionDeniedError()
    return CurrentContext(user=user, role=role, team_id=team_id)


ProtocolById = Annotated[CurrentContext, Depends(_protocol_by_id_context)]
ProtocolByIdReader = Annotated[CurrentContext, Depends(_protocol_by_id_reader_context)]


# ─────────────────────────────────────────────────────────────
# Эндпоинты
# ─────────────────────────────────────────────────────────────

@router.post(
    "/teams/{team_id}/protocols",
    response_model=ProtocolOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_protocol(
    team_id: int,
    data: ProtocolCreate,
    ctx: ProtocolWriter,
    db: DbSession,
):
    """Создать протокол собрания (только Тимлид)."""
    protocol = await service.create_protocol(db, team_id, data, ctx.user.id)
    await db.commit()
    return ProtocolOut(
        id=protocol.id,
        team_id=protocol.team_id,
        topic=protocol.topic,
        meeting_date=protocol.meeting_date,
        current_issues=protocol.current_issues,
        conclusions=protocol.conclusions,
        decisions=protocol.decisions,
        created_at=protocol.created_at,
        participants_count=len(data.participant_ids),
        tasks_count=0,
    )


@router.get("/teams/{team_id}/protocols", response_model=list[ProtocolOut])
async def list_protocols(
    team_id: int,
    _: ProtocolReader,
    db: DbSession,
):
    """Список протоколов команды (отсортирован по дате убывания)."""
    protocols = await service.list_protocols(db, team_id)
    result = []
    for protocol in protocols:
        participants_count = await db.scalar(
            select(func.count()).where(
                ProtocolParticipant.protocol_id == protocol.id
            )
        ) or 0
        tasks_count = await service.get_tasks_count(db, protocol.id)
        result.append(
            ProtocolOut(
                id=protocol.id,
                team_id=protocol.team_id,
                topic=protocol.topic,
                meeting_date=protocol.meeting_date,
                current_issues=protocol.current_issues,
                conclusions=protocol.conclusions,
                decisions=protocol.decisions,
                created_at=protocol.created_at,
                participants_count=participants_count,
                tasks_count=tasks_count,
            )
        )
    return result


@router.patch("/protocols/{protocol_id}", response_model=ProtocolOut)
async def update_protocol(
    protocol_id: int,
    data: ProtocolUpdate,
    _: ProtocolById,
    db: DbSession,
):
    """Редактировать протокол (только Тимлид)."""
    protocol = await service.get_protocol(db, protocol_id)
    protocol = await service.update_protocol(db, protocol, data)
    await db.commit()

    participants_count = await db.scalar(
        select(func.count()).where(ProtocolParticipant.protocol_id == protocol_id)
    ) or 0
    tasks_count = await service.get_tasks_count(db, protocol_id)

    return ProtocolOut(
        id=protocol.id,
        team_id=protocol.team_id,
        topic=protocol.topic,
        meeting_date=protocol.meeting_date,
        current_issues=protocol.current_issues,
        conclusions=protocol.conclusions,
        decisions=protocol.decisions,
        created_at=protocol.created_at,
        participants_count=participants_count,
        tasks_count=tasks_count,
    )


@router.get("/protocols/{protocol_id}", response_model=ProtocolDetailOut)
async def get_protocol(
    protocol_id: int,
    ctx: ProtocolByIdReader,
    db: DbSession,
):
    """Карточка протокола с участниками и задачами."""
    protocol = await service.get_protocol(db, protocol_id)
    participants = await service.get_participants(db, protocol_id)
    tasks_count = await service.get_tasks_count(db, protocol_id)

    tasks_result = await db.execute(
        select(Task.id, Task.name, Task.status, Task.assignee_id)
        .where(Task.protocol_id == protocol_id)
        .order_by(Task.id)
    )
    tasks = [
        {
            "id": r.id,
            "name": r.name,
            "status": r.status.value,
            "assignee_id": r.assignee_id,
        }
        for r in tasks_result.all()
    ]

    return ProtocolDetailOut(
        id=protocol.id,
        team_id=protocol.team_id,
        topic=protocol.topic,
        meeting_date=protocol.meeting_date,
        current_issues=protocol.current_issues,
        conclusions=protocol.conclusions,
        decisions=protocol.decisions,
        created_at=protocol.created_at,
        participants_count=len(participants),
        tasks_count=tasks_count,
        participants=[
            ProtocolParticipantOut(
                user_id=p.id,
                last_name=p.last_name,
                first_name=p.first_name,
                middle_name=p.middle_name,
            )
            for p in participants
        ],
        tasks=tasks,
    )


@router.post(
    "/protocols/{protocol_id}/tasks",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_task_from_protocol(
    protocol_id: int,
    data: TaskFromProtocolCreate,
    ctx: ProtocolById,
    db: DbSession,
):
    """Создать задачу из протокола (только Тимлид)."""
    task = await service.create_task_from_protocol(db, protocol_id, data, ctx.user.id)
    await db.commit()
    return task