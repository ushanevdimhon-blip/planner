import logging

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import ROLE_BY_NAME, Role, account_role
from app.core.security import hash_password
from app.modules.users.models import Organization, Role as RoleRow, User
from app.modules.users.schemas import (
    AdminUserCreate, CuratorOut, OrganizationOut, ProfileOut, ProfileUpdate,
)


logger = logging.getLogger(__name__)

ROLE_NAME_BY_CODE = {role.value: name for name, role in ROLE_BY_NAME.items()}
TAKEN = "login or email is already taken"
EMAIL_TAKEN = "email is already taken"


async def _profile(db: AsyncSession, user: User) -> ProfileOut:
    org = await db.get(Organization, user.organization_id) if user.organization_id else None
    return ProfileOut(
        id=user.id, login=user.login, last_name=user.last_name, first_name=user.first_name,
        middle_name=user.middle_name, phone=user.phone, email=user.email,
        organization=OrganizationOut(id=org.id, name=org.name) if org else None,
        role=account_role(user).value, role_name=user.role.name,
    )


async def _email_taken(db: AsyncSession, email: str, exclude_id: int | None = None) -> bool:
    q = select(User.id).where(func.lower(User.email) == email.lower())
    if exclude_id is not None:
        q = q.where(User.id != exclude_id)
    return await db.scalar(q.limit(1)) is not None


async def get_profile(db: AsyncSession, user: User) -> ProfileOut:
    return await _profile(db, user)


async def update_profile(db: AsyncSession, user: User, data: ProfileUpdate) -> ProfileOut:
    changes = data.model_dump(exclude_unset=True)

    if "organization_id" in changes and await db.get(Organization, changes["organization_id"]) is None:
        raise NotFoundError("organization not found")
    if "email" in changes and await _email_taken(db, changes["email"], exclude_id=user.id):
        raise ConflictError(EMAIL_TAKEN)

    for field, value in changes.items():
        setattr(user, field, value)
    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        raise ConflictError(EMAIL_TAKEN)
    return await _profile(db, user)


async def admin_create_user(db: AsyncSession, data: AdminUserCreate, admin_id: int) -> ProfileOut:
    role_row = await db.scalar(select(RoleRow).where(RoleRow.name == ROLE_NAME_BY_CODE[data.role]))
    if role_row is None:
        raise NotFoundError("role is not seeded")
    if await db.get(Organization, data.organization_id) is None:
        raise NotFoundError("organization not found")

    login_taken = await db.scalar(
        select(User.id).where(func.lower(User.login) == data.login.lower()).limit(1)
    )
    if login_taken is not None or await _email_taken(db, data.email):
        raise ConflictError(TAKEN)

    user = User(
        login=data.login, hashed_password=hash_password(data.password),
        last_name=data.last_name, first_name=data.first_name, middle_name=data.middle_name,
        phone=data.phone, email=data.email, role_id=role_row.id,
        organization_id=data.organization_id,
    )
    try:
        async with db.begin_nested():
            db.add(user)
            await db.flush()
    except IntegrityError:
        raise ConflictError(TAKEN)
    logger.info("admin %s created user %s with role %s", admin_id, user.id, data.role)
    await db.refresh(user, ["role"])
    return await _profile(db, user)


async def list_curators(db: AsyncSession) -> list[CuratorOut]:
    rows = await db.execute(
        select(User.id, User.last_name, User.first_name, User.middle_name)
        .join(RoleRow, RoleRow.id == User.role_id)
        .where(RoleRow.name == ROLE_NAME_BY_CODE[Role.CURATOR.value])
        .order_by(User.last_name, User.first_name)
    )
    return [CuratorOut(id=r.id, last_name=r.last_name, first_name=r.first_name,
                       middle_name=r.middle_name) for r in rows]
