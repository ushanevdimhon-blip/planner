"""API endpoints для проектов."""

from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.dependencies import DbSession, CurrentUser
from app.core.exceptions import NotFoundError
from app.core.permissions import Action, require, require_in, CurrentContext, get_effective_role
from app.core.visibility import visible_projects
from app.modules.projects import service
from app.modules.projects.models import Project
from app.modules.projects.schemas import (
    ProjectCreateIn,
    ProjectOut,
    ProjectPatchIn,
    CuratorOut,
)

router = APIRouter(prefix="/projects", tags=["projects"])

# Зависимости
Organizer = Annotated[CurrentUser, Depends(require(Action.PROJECT_CREATE))]
ProjectUpdater = Annotated[
    CurrentContext, Depends(require_in(Action.PROJECT_UPDATE, project_param="project_id"))
]

ProjectDeleter = Annotated[
    CurrentContext, Depends(require_in(Action.PROJECT_DELETE, project_param="project_id"))
]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    user: Organizer,
    body: ProjectCreateIn,
    db: DbSession,
):
    """Создать проект (только Организатор)."""
    project = await service.create_project(db, user.id, body)
    await db.commit()
    return project

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(project_id: int, _: ProjectDeleter, db: DbSession):
    """Удалить проект (только Организатор)."""
    project = await service.get_project(db, project_id)
    await db.delete(project)
    await db.commit()


@router.get("", response_model=list[ProjectOut])
async def list_projects(user: CurrentUser, db: DbSession):
    """Список проектов, видимых пользователю."""
    query = visible_projects(user)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(project_id: int, user: CurrentUser, db: DbSession):
    """Карточка проекта (проверка видимости) с ролью пользователя в этом проекте."""
    query = visible_projects(user).where(Project.id == project_id)
    result = await db.execute(query)
    project = result.scalar_one_or_none()
    if project is None:
        raise NotFoundError("project not found")

    role = await get_effective_role(db, user, project_id=project_id)
    return ProjectOut.model_validate(project).model_copy(
        update={"my_role": role.value if role else None}
    )


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: int,
    ctx: ProjectUpdater,
    body: ProjectPatchIn,
    db: DbSession,
):
    """Редактировать проект (только Организатор)."""
    project = await service.get_project(db, project_id)
    project = await service.update_project(db, project, body)
    await db.commit()
    return project


@router.get("/users/curators", response_model=list[CuratorOut])
async def list_curators(user: Organizer, db: DbSession):
    """Список кураторов для выпадающего списка (только Организатор)."""
    curators = await service.get_curators(db)
    return curators