"""Бизнес-логика для проектов."""

import logging
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.exceptions import ConflictError, NotFoundError
from app.modules.projects.models import Project
from app.modules.projects.schemas import ProjectCreateIn, ProjectPatchIn
from app.modules.users.models import User, Role

import app.core.events as events
from app.core.events import CurationAssigned

logger = logging.getLogger(__name__)

CURATOR_ROLE_NAME = "Куратор"


async def _validate_curator(db: AsyncSession, curator_id: int) -> User:
    """Проверяет, что пользователь существует и имеет роль Куратор."""
    user = await db.get(User, curator_id, options=[selectinload(User.role)])
    if user is None:
        raise NotFoundError("curator not found")
    if user.role is None or user.role.name != CURATOR_ROLE_NAME:
        raise NotFoundError("user is not a curator")
    return user


async def create_project(
    db: AsyncSession, organizer_id: int, data: ProjectCreateIn
) -> Project:
    """Создаёт проект. Проверяет куратора если указан."""
    if data.curator_id is not None:
        actor = await _validate_curator(db, data.curator_id)

    project = Project(
        organizer_id=organizer_id,
        curator_id=data.curator_id,
        name=data.name,
        description=data.description,
        start_date=data.start_date,
        end_date=data.end_date,
        goal=data.goal,
    )
    db.add(project)
    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        logger.error("project creation failed: organizer=%s", organizer_id)
        raise ConflictError("project validation failed")
    if project.curator_id is not None:
        await events.publish(db, CurationAssigned(
            project_id=project.id, project_name=project.name,
            user_id=project.curator_id, actor_id=actor.id))
    return project


async def get_project(db: AsyncSession, project_id: int) -> Project:
    """Получает проект по ID."""
    project = await db.get(Project, project_id)
    if project is None:
        raise NotFoundError("project not found")
    return project


async def update_project(
    db: AsyncSession, project: Project, data: ProjectPatchIn
) -> Project:
    """Обновляет проект."""
    update_data = data.model_dump(exclude_unset=True)

    # Валидация curator_id до применения изменений
    if "curator_id" in update_data and update_data["curator_id"] is not None:
        await _validate_curator(db, update_data["curator_id"])

    for key, value in update_data.items():
        setattr(project, key, value)

    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        logger.error("project update failed: project_id=%s", project.id)
        raise ConflictError("project update failed")
    if "curator_id" in update_data and update_data["curator_id"] is not None:
        await events.publish(db, CurationAssigned(
            project_id=project.id,
            project_name=project.name,
            user_id=update_data["curator_id"])
        )
    return project


async def get_curators(db: AsyncSession) -> list[User]:
    """Получает список пользователей с ролью Куратор."""
    result = await db.execute(
        select(User)
        .join(Role, User.role_id == Role.id)
        .where(Role.name == CURATOR_ROLE_NAME)
        .order_by(User.last_name, User.first_name)
    )
    return list(result.scalars().all())