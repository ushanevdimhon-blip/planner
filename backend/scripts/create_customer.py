"""Создание тестового Заказчика для проверки API организаций."""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.modules.users.models import User, Role, Organization       # noqa: F401
from app.modules.projects.models import Project                     # noqa: F401
from app.modules.teams.models import Team, TeamMember               # noqa: F401
from app.modules.tasks.models import Epic, Task, Subtask            # noqa: F401
from app.modules.invitations.models import Invitation               # noqa: F401
from app.modules.sprints.models import Sprint                       # noqa: F401
from app.modules.protocols.models import Protocol, ProtocolParticipant  # noqa: F401
from app.modules.schedule.models import Schedule                    # noqa: F401
from app.modules.notifications.models import Notification           # noqa: F401


async def create_customer():
    async with SessionLocal() as session:
        # Найди роль Заказчик
        role = await session.scalar(select(Role).where(Role.name == "Заказчик"))
        if role is None:
            print("❌ Роль 'Заказчик' не найдена. Запусти сидер ролей.")
            return
        
        # Найди первую организацию (или создай)
        org = await session.scalar(select(Organization).limit(1))
        if org is None:
            org = Organization(name="Тестовая организация")
            session.add(org)
            await session.flush()
        
        # Проверь, есть ли уже заказчик
        existing = await session.scalar(select(User).where(User.login == "customer"))
        if existing:
            print("⚠️  Пользователь 'customer' уже существует")
            return
        
        # Создай заказчика
        customer = User(
            login="customer",
            hashed_password=hash_password("customer123"),
            email="customer@example.com",
            last_name="Заказчик",
            first_name="Тест",
            role_id=role.id,
            organization_id=org.id,
        )
        session.add(customer)
        await session.commit()
        print("✅ Заказчик создан: login=customer, password=customer123")


if __name__ == "__main__":
    asyncio.run(create_customer())