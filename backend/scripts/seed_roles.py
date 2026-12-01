"""Сидер справочных ролей.

Запускается один раз после применения миграций.
Идемпотентен: если роли уже есть — ничего не делает.
"""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionLocal

# Импортируем ВСЕ модели, чтобы SQLAlchemy зарегистрировал все классы
# до первого запроса. Иначе relationship'ы с TeamMember, Project и т.д.
# не смогут разрешить имена и упадут с KeyError.
from app.modules.users.models import User, Role, Organization  
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.invitations.models import Invitation
from app.modules.tasks.models import Epic, Task, Subtask 
from app.modules.sprints.models import Sprint
from app.modules.protocols.models import Protocol, ProtocolParticipant 
from app.modules.schedule.models import Schedule
from app.modules.notifications.models import Notification


# Роли по бэклогу: Организатор, Куратор, Студент, Заказчик
# (Тимлид — это роль в команде, хранится в team_members.role, не здесь)
ROLES_DATA = [
    {"name": "Организатор", "description": "Создаёт проекты и команды, управляет проектом"},
    {"name": "Куратор", "description": "Курирует проект, назначает роли в командах"},
    {"name": "Студент", "description": "Участник команды, выполняет задачи"},
    {"name": "Заказчик", "description": "Заказчик проекта, принимает результаты"},
]


async def seed_roles():
    """Вставить роли, если их ещё нет."""
    async with SessionLocal() as session:
        for role_data in ROLES_DATA:
            # Проверяем, есть ли уже такая роль
            existing = await session.execute(
                select(Role).where(Role.name == role_data["name"])
            )
            if existing.scalar_one_or_none() is None:
                role = Role(**role_data)
                session.add(role)
                print(f"✅ Добавлена роль: {role_data['name']}")
            else:
                print(f"⏭️  Роль уже есть: {role_data['name']}")
        
        await session.commit()
        print("🎉 Сидер ролей завершён")


if __name__ == "__main__":
    asyncio.run(seed_roles())