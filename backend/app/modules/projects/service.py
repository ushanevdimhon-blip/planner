"""Бизнес-логика для проектов."""

import logging
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundError
from app.modules.projects.models import Project
from app.modules.projects.schemas import ProjectCreateIn, ProjectPatchIn
from app.modules.users.models import User, Role

logger = logging.getLogger(__name__)


async def create_project(
    db: AsyncSession, organizer_id: int, data: ProjectCreateIn
) -> Project:
    """Создаёт проект. Проверяет куратора если указан."""
    # Проверка куратора
    if data.curator_id is not None:
        curator = await db.get(User, data.curator_id)
        if curator is None:
            raise NotFoundError("curator not found")
        # Проверка что куратор имеет роль "Куратор"
        if curator.role is None or curator.role.name != "Куратор":
            raise NotFoundError("user is not a curator")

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
    await db.flush()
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
    for key, value in update_data.items():
        setattr(project, key, value)
    await db.flush()
    return project


async def get_curators(db: AsyncSession) -> list[User]:
    """Получает список пользователей с ролью Куратор."""
    result = await db.execute(
        select(User)
        .join(Role, User.role_id == Role.id)
        .where(Role.name == "Куратор")
        .order_by(User.last_name, User.first_name)
    )
    return list(result.scalars().all())