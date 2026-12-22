"""Бизнес-логика для протоколов собраний."""

import logging
from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.exceptions import ConflictError, NotFoundError
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.protocols.schemas import ProtocolCreate, ProtocolUpdate, TaskFromProtocolCreate
from app.modules.tasks.models import Epic, Task, TaskStatus, TaskPriority
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import User

from app.core import events
from app.core.events import ProtocolCreated, TaskAssigned

logger = logging.getLogger(__name__)

PROTOCOL_TAG_PREFIX = "из протокола"


async def create_protocol(
    db: AsyncSession, team_id: int, data: ProtocolCreate, actor_id: int
) -> Protocol:
    """Создаёт протокол собрания."""
    participant_ids = list(dict.fromkeys(data.participant_ids))
    # Проверка, что команда существует
    team = await db.get(Team, team_id)
    if team is None:
        raise NotFoundError("team not found")

    # Проверка, что все участники состоят в команде
    if participant_ids:
        members = await db.scalars(
            select(TeamMember.user_id).where(
                TeamMember.team_id == team_id,
                TeamMember.user_id.in_(participant_ids),
            )
        )
        member_ids = set(members.all())
        invalid = set(participant_ids) - member_ids
        if invalid:
            raise NotFoundError(f"users {invalid} are not members of team {team_id}")

    protocol = Protocol(
        team_id=team_id,
        topic=data.topic,
        meeting_date=data.meeting_date,
    )
    db.add(protocol)
    await db.flush()

    # Добавляем участников
    for user_id in participant_ids:
        participant = ProtocolParticipant(user_id=user_id, protocol_id=protocol.id)
        db.add(participant)

    await db.flush()

    await events.publish(db, ProtocolCreated(
        protocol_id=protocol.id, team_id=team_id, topic=protocol.topic,
        participant_ids=tuple(participant_ids), actor_id=actor_id))

    return protocol


async def update_protocol(
    db: AsyncSession, protocol: Protocol, data: ProtocolUpdate
) -> Protocol:
    """Редактирует протокол."""
    update_data = data.model_dump(exclude_unset=True)

    # Если обновляются участники, проверяем принадлежность к команде
    if "participant_ids" in update_data:
        members = await db.scalars(
            select(TeamMember.user_id).where(
                TeamMember.team_id == protocol.team_id,
                TeamMember.user_id.in_(update_data["participant_ids"]),
            )
        )
        member_ids = set(members.all())
        invalid = set(update_data["participant_ids"]) - member_ids
        if invalid:
            raise NotFoundError(f"users {invalid} are not members of team {protocol.team_id}")

        # Удаляем старых участников
        await db.execute(
            ProtocolParticipant.__table__.delete().where(
                ProtocolParticipant.protocol_id == protocol.id
            )
        )

        # Добавляем новых
        for user_id in update_data["participant_ids"]:
            participant = ProtocolParticipant(user_id=user_id, protocol_id=protocol.id)
            db.add(participant)

        del update_data["participant_ids"]

    for key, value in update_data.items():
        setattr(protocol, key, value)

    await db.flush()
    return protocol


async def list_protocols(db: AsyncSession, team_id: int) -> list[Protocol]:
    """Список протоколов команды (отсортирован по дате убывания)."""
    result = await db.execute(
        select(Protocol)
        .where(Protocol.team_id == team_id)
        .order_by(Protocol.meeting_date.desc())
    )
    return list(result.scalars().all())


async def get_protocol(db: AsyncSession, protocol_id: int) -> Protocol:
    """Получает протокол по ID."""
    protocol = await db.get(Protocol, protocol_id)
    if protocol is None:
        raise NotFoundError("protocol not found")
    return protocol


async def get_participants(db: AsyncSession, protocol_id: int) -> list[User]:
    """Получает участников протокола."""
    result = await db.execute(
        select(User)
        .join(ProtocolParticipant, ProtocolParticipant.user_id == User.id)
        .where(ProtocolParticipant.protocol_id == protocol_id)
        .order_by(User.last_name, User.first_name)
    )
    return list(result.scalars().all())


async def get_tasks_count(db: AsyncSession, protocol_id: int) -> int:
    """Считает количество задач, созданных из протокола."""
    count = await db.scalar(
        select(func.count()).where(Task.protocol_id == protocol_id)
    )
    return count or 0


async def create_task_from_protocol(
    db: AsyncSession, protocol_id: int, data: TaskFromProtocolCreate, actor_id: int
) -> Task:
    """Создаёт задачу из протокола."""
    protocol = await db.get(Protocol, protocol_id)
    if protocol is None:
        raise NotFoundError("protocol not found")

    # Проверяем, что исполнитель (если указан) является участником протокола
    if data.assignee_id is not None:
        is_participant = await db.scalar(
            select(ProtocolParticipant.user_id).where(
                ProtocolParticipant.protocol_id == protocol_id,
                ProtocolParticipant.user_id == data.assignee_id,
            )
        )
        if is_participant is None:
            raise NotFoundError(f"user {data.assignee_id} is not a participant of protocol {protocol_id}")

    # Находим или создаём Epic для протокола
    epic = await db.scalar(
        select(Epic).where(Epic.team_id == protocol.team_id, Epic.name == "Задачи из протоколов")
    )
    if epic is None:
        epic = Epic(team_id=protocol.team_id, name="Задачи из протоколов")
        db.add(epic)
        await db.flush()

    task = Task(
        team_id=protocol.team_id,
        epic_id=epic.id,
        protocol_id=protocol_id,
        name=data.name,
        description=data.description,
        status=TaskStatus.NEW,
        priority=TaskPriority(data.priority),
        assignee_id=data.assignee_id,
        tags=f"{PROTOCOL_TAG_PREFIX} #{protocol_id}",
    )
    db.add(task)
    await db.flush()

    if task.assignee_id is not None:
        await events.publish(db, TaskAssigned(
            task_id=task.id, task_name=task.name, assignee_id=task.assignee_id,
            actor_id=actor_id, protocol_id=protocol_id))

    return task