"""Создание первого администратора (задача №16).

Запуск из корня бэкенда, после `alembic upgrade head` и до uvicorn:
    python -m scripts.bootstrap_admin

Переменные окружения (обычно из .env):
    DATABASE_URL     обязательна, с драйвером asyncpg
    ADMIN_LOGIN      обязательна
    ADMIN_PASSWORD   обязательна, не короче 8 символов
    ADMIN_EMAIL      обязательна
    ADMIN_LAST_NAME  по умолчанию «Администратор»
    ADMIN_FIRST_NAME по умолчанию «Системный»
    ADMIN_ORGANIZATION  необязательна: название организации (создаётся, если её нет)

Идемпотентность: если администратор уже есть, скрипт ничего не меняет, в том числе пароль.
Пароль хранится только в виде хэша и в логи не попадает. Код возврата: 0 — успех или
администратор уже есть, 1 — ошибка настройки или данных.
"""
import asyncio
import logging
import sys
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import setup_logger
from app.modules.users.models import User, Role, Organization      # noqa: F401
from app.modules.projects.models import Project                    # noqa: F401
from app.modules.teams.models import Team, TeamMember              # noqa: F401
from app.modules.tasks.models import Epic, Task, Subtask           # noqa: F401
from app.modules.invitations.models import Invitation              # noqa: F401
from app.modules.sprints.models import Sprint                      # noqa: F401
from app.modules.protocols.models import Protocol                  # noqa: F401
from app.modules.notifications.models import NotificationStatus, Notification # noqa: F401
from app.modules.schedule.models import Schedule                   # noqa: F401

from app.core.config import settings
from app.core.db import SessionLocal, engine
from app.core.permissions import ROLE_BY_NAME, Role
from app.core.security import hash_password
from app.modules.users.models import Organization, Role as RoleRow, User

logger = logging.getLogger("bootstrap_admin")

ADMIN_ROLE_NAME = next(name for name, role in ROLE_BY_NAME.items() if role is Role.ADMIN)
MIN_PASSWORD_LENGTH = 8
LOCK_KEY = 7_160_001  # ключ advisory-lock: два одновременных запуска не создадут двух администраторов


class BootstrapError(Exception):
    """Ошибка настройки или данных: скрипт завершается с кодом 1."""


@dataclass(frozen=True)
class AdminConfig:
    login: str
    password: str
    email: str
    last_name: str = "Администратор"
    first_name: str = "Системный"
    organization: str | None = None

    @classmethod
    def from_env(cls, env: Mapping[str, str | None]) -> "AdminConfig":
        """env: словарь настроек (settings.model_dump() или обычный dict в тестах)."""
        missing = [k for k in ("ADMIN_LOGIN", "ADMIN_PASSWORD", "ADMIN_EMAIL") if not env.get(k)]
        if missing:
            raise BootstrapError(f"missing environment variables: {', '.join(missing)}")
        password = env["ADMIN_PASSWORD"]
        if len(password) < MIN_PASSWORD_LENGTH:
            raise BootstrapError(f"ADMIN_PASSWORD must be at least {MIN_PASSWORD_LENGTH} characters")
        login = env["ADMIN_LOGIN"].strip()
        if len(login) < 3:
            raise BootstrapError("ADMIN_LOGIN must be at least 3 characters")
        return cls(
            login=login,
            password=password,
            email=env["ADMIN_EMAIL"].strip(),
            last_name=env.get("ADMIN_LAST_NAME") or cls.last_name,
            first_name=env.get("ADMIN_FIRST_NAME") or cls.first_name,
            organization=(env.get("ADMIN_ORGANIZATION") or "").strip() or None,
        )


async def ensure_admin(session: AsyncSession, cfg: AdminConfig) -> bool:
    """Создаёт администратора, если его нет. True — создан, False — уже существует.
    Транзакцию (commit) открывает и закрывает вызывающий код."""
    await session.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": LOCK_KEY})

    role = await session.scalar(select(RoleRow).where(RoleRow.name == ADMIN_ROLE_NAME))
    if role is None:
        raise BootstrapError(f"role '{ADMIN_ROLE_NAME}' not found: run `alembic upgrade head` first")

    if await session.scalar(select(User.id).where(User.role_id == role.id).limit(1)) is not None:
        logger.info("administrator already exists, nothing to do")
        return False

    clash = await session.scalar(
        select(User.id).where(
            or_(func.lower(User.login) == cfg.login.lower(), func.lower(User.email) == cfg.email.lower())
        ).limit(1)
    )
    if clash is not None:
        raise BootstrapError("ADMIN_LOGIN or ADMIN_EMAIL is already used by another user")

    organization_id = None
    if cfg.organization:
        org = await session.scalar(select(Organization).where(Organization.name == cfg.organization))
        if org is None:
            org = Organization(name=cfg.organization)
            session.add(org)
            await session.flush()
        organization_id = org.id

    session.add(User(
        login=cfg.login,
        hashed_password=hash_password(cfg.password),
        last_name=cfg.last_name,
        first_name=cfg.first_name,
        email=cfg.email,
        role_id=role.id,
        organization_id=organization_id,
    ))
    await session.flush()
    logger.info("administrator created: login=%s", cfg.login)  # пароль в лог не пишем
    return True


async def main() -> int:
    try:
        cfg = AdminConfig.from_env(settings.model_dump())
    except BootstrapError as exc:
        logger.error("%s", exc)
        return 1

    try:
        async with SessionLocal() as session, session.begin():
            await ensure_admin(session, cfg)
    except BootstrapError as exc:
        logger.error("%s", exc)
        return 1
    finally:
        await engine.dispose()
    return 0


if __name__ == "__main__":
    setup_logger()
    sys.exit(asyncio.run(main()))