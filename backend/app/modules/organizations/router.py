"""API endpoints для справочника организаций."""

from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.core.dependencies import DbSession, CurrentUser
from app.core.permissions import Action, require
from app.modules.organizations import service
from app.modules.organizations.schemas import (
    OrganizationCreate,
    OrganizationOut,
)

router = APIRouter(prefix="/organizations", tags=["organizations"])

OrganizationCreator = Annotated[
    CurrentUser, Depends(require(Action.ORGANIZATION_CREATE))
]


@router.get("", response_model=list[OrganizationOut])
async def get_organizations(db: DbSession):
    """Публичный список организаций (для выпадающего списка при регистрации).
    Доступно без авторизации — зависимости CurrentUser нет."""
    return await service.list_organizations(db)


@router.post(
    "",
    response_model=OrganizationOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_organization(
    _: OrganizationCreator,
    body: OrganizationCreate,
    db: DbSession,
):
    """Создать организацию (только Заказчик)."""
    org = await service.create_organization(db, body)
    await db.commit()
    return org