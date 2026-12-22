"""Подписчики событий: собирают текст из шаблона, сохраняют уведомление, ставят push (№88).

Импортируется один раз при старте приложения (main.py), чтобы подписки зарегистрировались.
"""
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import (ProtocolCreated, TaskAssigned, subscribe,
                             MemberAdded, MemberRemoved, CurationAssigned, RoleChanged, TasksMovedToSprint)
from app.core.ws import emit_after_commit
from app.modules.notifications import service

TEMPLATES = {
    "protocol_created": "Вас добавили в протокол собрания «{topic}»",
    "task_assigned": "Вас назначили ответственным по задаче: «{task_name}»",
    "task_assigned_protocol": "Вас назначили ответственным по задаче: «{task_name}» из протокола",
    "member_added": "Вас добавили в команду «{team_name}»",
    "member_removed": "Вас исключили из команды «{team_name}»",
    "curator_assigned": "Вас назначили куратором проекта «{project_name}»",
    "role_changed": "Вам изменили роль на «{new_role}» в команде «{team_name}»",
    "tasks_moved_to_sprint": "Задача «{task_name}» перенесена в спринт «{sprint_name}»",
    "tasks_moved_to_sprint_many": "В спринт «{sprint_name}» перенесено ваших задач: {count}",
}


async def _notify(db: AsyncSession, user_id: int, text: str) -> None:
    n = await service.create_notification(db, user_id, text)
    emit_after_commit(db, f"user:{user_id}", "notification", {
        "id": n.id, "text": n.text, "status": n.status.value,
        "created_at": n.created_at.isoformat() if n.created_at else None,
    })  # последним шагом: упавший обработчик не оставляет push


@subscribe(ProtocolCreated)
async def on_protocol_created(db: AsyncSession, e: ProtocolCreated) -> None:
    for user_id in dict.fromkeys(e.participant_ids):
        await _notify(db, user_id, TEMPLATES["protocol_created"].format(topic=e.topic))


@subscribe(TaskAssigned)
async def on_task_assigned(db: AsyncSession, e: TaskAssigned) -> None:
    key = "task_assigned_protocol" if e.protocol_id else "task_assigned"
    await _notify(db, e.assignee_id, TEMPLATES[key].format(task_name=e.task_name))


@subscribe(MemberAdded)
async def on_member_added(db: AsyncSession, e: MemberAdded) -> None:
    await _notify(db, e.user_id, TEMPLATES["member_added"].format(team_name=e.team_name))


@subscribe(MemberRemoved)
async def on_member_removed(db: AsyncSession, e: MemberRemoved) -> None:
    await _notify(db, e.user_id, TEMPLATES["member_removed"].format(team_name=e.team_name))


@subscribe(CurationAssigned)
async def on_curator_assigned(db: AsyncSession, e: CurationAssigned) -> None:
    await _notify(db, e.user_id, TEMPLATES["curator_assigned"].format(project_name=e.project_name))


@subscribe(RoleChanged)
async def on_role_changed(db: AsyncSession, e: RoleChanged) -> None:
    await _notify(db, e.user_id, TEMPLATES["role_changed"].format(team_name=e.team_name, new_role=e.new_role))


@subscribe(TasksMovedToSprint)
async def on_tasks_moved_to_sprint(db: AsyncSession, e: TasksMovedToSprint) -> None:
    by_user: dict[int, list[str]] = {}
    for user_id, task_name in e.items:
        by_user.setdefault(user_id, []).append(task_name)
    for user_id, names in by_user.items():
        if len(names) == 1:
            text = TEMPLATES["tasks_moved_to_sprint"].format(task_name=names[0], sprint_name=e.sprint_name)
        else:
            text = TEMPLATES["tasks_moved_to_sprint_many"].format(count=len(names), sprint_name=e.sprint_name)
        await _notify(db, user_id, text)
