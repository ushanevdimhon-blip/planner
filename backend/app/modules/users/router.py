from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.core.permissions import Action, require
from app.modules.users import service
from app.modules.users.models import User
from app.modules.users.schemas import (
    AdminUserCreate, CuratorOut, ProfileOut, ProfileUpdate,
)

router = APIRouter(tags=["users"])

# Администратор: user:create (только он заводит Организаторов, Кураторов, Заказчиков)
AdminOnly = Annotated[User, Depends(require(Action.USER_CREATE))]
# Список кураторов нужен форме проекта: доступен тому, кто создаёт проекты (Организатор)
ProjectCreator = Annotated[User, Depends(require(Action.PROJECT_CREATE))]


@router.get("/users/me", response_model=ProfileOut)
async def get_me(user: CurrentUser, db: DbSession):
    return await service.get_profile(db, user)


@router.patch("/users/me", response_model=ProfileOut)
async def update_me(data: ProfileUpdate, user: CurrentUser, db: DbSession):
    profile = await service.update_profile(db, user, data)
    await db.commit()
    return profile


@router.get("/users", response_model=list[CuratorOut])
async def list_users(_: ProjectCreator, db: DbSession, role: Annotated[Literal["curator"], Query()]):
    """GET /users?role=curator: пока только кураторы (выпадающий список в форме проекта)."""
    return await service.list_curators(db)


@router.post("/admin/users", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
async def admin_create_user(data: AdminUserCreate, admin: AdminOnly, db: DbSession):
    profile = await service.admin_create_user(db, data, admin.id)
    await db.commit()
    return profile
