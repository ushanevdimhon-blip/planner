"""Сидер справочных ролей.

Запускается один раз после применения миграций.
Идемпотентен: если роли уже есть — ничего не делает.
"""
import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionLocal, engine
from app.core.logger import setup_logger
from app.core.permissions import ROLE_BY_NAME

# Импортируем ВСЕ модели, чтобы SQLAlchemy зарегистрировал все классы
# до первого запроса. Иначе relationship'ы с TeamMember, Project и т.д.
# не смогут разрешить имена и упадут с KeyError.
from app.modules.users.models import User, Role, Organization      # noqa: F401
from app.modules.projects.models import Project                    # noqa: F401
from app.modules.teams.models import Team, TeamMember              # noqa: F401
from app.modules.invitations.models import Invitation              # noqa: F401
from app.modules.tasks.models import Epic, Task, Subtask           # noqa: F401
from app.modules.sprints.models import Sprint                      # noqa: F401
from app.modules.protocols.models import Protocol, ProtocolParticipant  # noqa: F401
from app.modules.schedule.models import Schedule                   # noqa: F401
from app.modules.notifications.models import Notification          # noqa: F401


logger = logging.getLogger("seed_roles")

ROLES_DATA = [
    {"name": "Администратор", "description": "Заводит Организаторов, Кураторов и Заказчиков"},
    {"name": "Организатор", "description": "Создаёт проекты и команды, управляет проектом"},
    {"name": "Куратор", "description": "Курирует проект, назначает роли в командах"},
    {"name": "Студент", "description": "Участник команды, выполняет задачи"},
    {"name": "Заказчик", "description": "Заказчик проекта, принимает результаты"},
]

# Названия должны совпадать с ROLE_BY_NAME, иначе account_role() упадёт с KeyError при входе
assert {r["name"] for r in ROLES_DATA} == set(ROLE_BY_NAME), "ROLES_DATA и ROLE_BY_NAME разошлись"


async def seed_roles() -> int:
    created = 0
    try:
        async with SessionLocal() as session, session.begin():
            existing = set(await session.scalars(select(Role.name)))
            for data in ROLES_DATA:
                if data["name"] in existing:
                    continue
                session.add(Role(**data))
                created += 1
                logger.info("role added: %s", data["name"])
    finally:
        await engine.dispose()
    logger.info("roles seeded: %s new, %s already existed", created, len(ROLES_DATA) - created)
    return created


if __name__ == "__main__":
    setup_logger()
    asyncio.run(seed_roles())