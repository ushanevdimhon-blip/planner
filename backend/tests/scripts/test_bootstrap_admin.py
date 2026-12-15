import logging

import pytest
import pytest_asyncio
from sqlalchemy import func, select

from app.core.permissions import ROLE_BY_NAME
from app.core.security import verify_password
from app.modules.users.models import Organization, Role as RoleRow, User
from scripts.bootstrap_admin import (
    ADMIN_ROLE_NAME, AdminConfig, BootstrapError, ensure_admin,
)

pytestmark = pytest.mark.asyncio

ENV = {"ADMIN_LOGIN": "root", "ADMIN_PASSWORD": "Str0ngPass!", "ADMIN_EMAIL": "root@example.com"}


@pytest.fixture
def cfg():
    return AdminConfig.from_env(ENV)


@pytest_asyncio.fixture
async def roles(db_session):
    """Справочник ролей без пользователей (фикстуру world не берём: в ней уже есть администратор)."""
    rows = {name: RoleRow(name=name) for name in ROLE_BY_NAME}
    db_session.add_all(rows.values())
    await db_session.flush()
    return rows


async def _admins(db):
    return (await db.scalars(
        select(User).join(RoleRow, RoleRow.id == User.role_id).where(RoleRow.name == ADMIN_ROLE_NAME)
    )).all()


# ---------- конфигурация ----------

@pytest.mark.parametrize("drop", ["ADMIN_LOGIN", "ADMIN_PASSWORD", "ADMIN_EMAIL"])
async def test_config_requires_login_password_email(drop):
    env = {k: v for k, v in ENV.items() if k != drop}
    with pytest.raises(BootstrapError, match=drop):
        AdminConfig.from_env(env)


async def test_config_rejects_short_password_without_echoing_it():
    with pytest.raises(BootstrapError) as exc:
        AdminConfig.from_env({**ENV, "ADMIN_PASSWORD": "short"})
    assert "short" not in str(exc.value)


async def test_config_defaults_and_optional_organization():
    cfg = AdminConfig.from_env({**ENV, "ADMIN_ORGANIZATION": "  Университет  "})
    assert (cfg.last_name, cfg.first_name, cfg.organization) == ("Администратор", "Системный", "Университет")


# ---------- создание ----------

async def test_creates_admin_on_empty_db(db_session, roles, cfg):
    assert await ensure_admin(db_session, cfg) is True
    admins = await _admins(db_session)
    assert [a.login for a in admins] == ["root"]
    assert admins[0].organization_id is None


async def test_password_is_stored_only_as_hash(db_session, roles, cfg):
    await ensure_admin(db_session, cfg)
    admin = (await _admins(db_session))[0]
    assert admin.hashed_password != cfg.password
    assert verify_password(cfg.password, admin.hashed_password)


async def test_password_never_logged(db_session, roles, cfg, caplog):
    with caplog.at_level(logging.DEBUG):
        await ensure_admin(db_session, cfg)
    assert cfg.password not in caplog.text
    assert "root" in caplog.text  # логин в логе есть


async def test_creates_organization_when_given(db_session, roles):
    cfg = AdminConfig.from_env({**ENV, "ADMIN_ORGANIZATION": "Университет"})
    await ensure_admin(db_session, cfg)
    org = await db_session.scalar(select(Organization).where(Organization.name == "Университет"))
    assert (await _admins(db_session))[0].organization_id == org.id


async def test_reuses_existing_organization(db_session, roles):
    db_session.add(Organization(name="Университет"))
    await db_session.flush()
    cfg = AdminConfig.from_env({**ENV, "ADMIN_ORGANIZATION": "Университет"})
    await ensure_admin(db_session, cfg)
    count = await db_session.scalar(
        select(func.count()).select_from(Organization).where(Organization.name == "Университет"))
    assert count == 1


# ---------- идемпотентность ----------

async def test_second_run_changes_nothing_and_keeps_password(db_session, roles, cfg):
    assert await ensure_admin(db_session, cfg) is True
    old_hash = (await _admins(db_session))[0].hashed_password

    other = AdminConfig.from_env({**ENV, "ADMIN_PASSWORD": "AnotherPass1!"})
    assert await ensure_admin(db_session, other) is False

    admins = await _admins(db_session)
    assert len(admins) == 1
    assert admins[0].hashed_password == old_hash  # пароль не перезаписан


async def test_does_not_create_second_admin_with_other_login(db_session, roles, cfg):
    await ensure_admin(db_session, cfg)
    other = AdminConfig.from_env({**ENV, "ADMIN_LOGIN": "second", "ADMIN_EMAIL": "second@example.com"})
    assert await ensure_admin(db_session, other) is False
    assert len(await _admins(db_session)) == 1


# ---------- ошибки данных ----------

async def test_fails_when_roles_not_seeded(db_session, cfg):
    with pytest.raises(BootstrapError, match="alembic upgrade head"):
        await ensure_admin(db_session, cfg)


@pytest.mark.parametrize("field,value", [("login", "taken"), ("email", "taken@example.com")])
async def test_fails_when_login_or_email_belongs_to_other_user(db_session, roles, field, value):
    student_role = roles[next(n for n, r in ROLE_BY_NAME.items() if r.value == "student")]
    db_session.add(User(login="taken", hashed_password="x", email="taken@example.com",
                        last_name="A", first_name="B", role_id=student_role.id))
    await db_session.flush()

    env = dict(ENV)
    env["ADMIN_LOGIN" if field == "login" else "ADMIN_EMAIL"] = value
    with pytest.raises(BootstrapError, match="already used"):
        await ensure_admin(db_session, AdminConfig.from_env(env))
    assert await _admins(db_session) == []
