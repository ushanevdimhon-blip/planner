"""Бизнес-логика для справочника организаций."""

import logging
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import ConflictError
from app.modules.users.models import Organization
from app.modules.organizations.schemas import OrganizationCreate

logger = logging.getLogger(__name__)

NAME_TAKEN = "organization name is already taken"


async def list_organizations(db: AsyncSession) -> list[Organization]:
    """Публичный список организаций (для выпадающего списка при регистрации)."""
    result = await db.execute(
        select(Organization).order_by(Organization.name)
    )
    return list(result.scalars().all())


async def create_organization(
    db: AsyncSession, data: OrganizationCreate
) -> Organization:
    """Создаёт организацию. Только для Заказчика."""
    org = Organization(
        name=data.name,
        address=data.address,
        phone=data.phone,
        email=data.email,
    )
    db.add(org)
    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        logger.error("organization name already taken: %s", data.name)
        raise ConflictError(NAME_TAKEN)
    return org