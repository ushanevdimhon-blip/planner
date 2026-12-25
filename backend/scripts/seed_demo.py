"""
Seed-скрипт для заполнения локальной БД демо-данными.

Создаёт реалистичную среду разработки:
- 5 системных ролей (Администратор, Организатор, Куратор, Студент, Заказчик)
- 2 организации, 2 проекта, 3 команды (2 в проекте A, 1 в проекте B)
- 13 пользователей (admin создаётся отдельно через bootstrap_admin)
- 6 эпиков, 14 задач, 14 подзадач
- 3 протокола с участниками
- 3 спринта (2 активных + 1 закрытый)
- 4 уведомления для student_a1 (mix new/read)
- 4 слота расписания для student_a1 на ближайшую неделю
- 1 действующее приглашение для команды A1

Идемпотентен: повторный запуск не создаёт дубликаты.
Флаг --reset сначала очищает демо-данные.

Требования:
- Таблицы должны быть созданы через Alembic: alembic upgrade head
- Сидер НЕ создаёт таблицы напрямую (иначе Alembic упадёт)

Запуск:
    cd backend
    alembic upgrade head          # сначала миграции
    python -m scripts.seed_demo
    python -m scripts.seed_demo --reset

Архитектура ролей:
- Системные роли (таблица roles): определяют базовые права
- Роль в команде (team_members.role): определяет права внутри команды
- "Тимлид" — это роль в команде, НЕ системная роль
- Тимлиды имеют системную роль "Студент" и роль "teamlead" в команде

Демо-доступы (пароль: demo-123 для всех, кроме admin):
- admin: Администратор (пароль из .env, создаётся через bootstrap_admin)
- organizer_a / organizer_b: Организатор
- curator_a / curator_b: Куратор
- teamlead_a1 / teamlead_a2: Тимлид (системная роль Студент, в команде teamlead)
- student_a1 / student_a2 / student_a3: Студент (команда А1)
- student_b1 / student_b2: Студент (команда B1, проект B)
- customer_a / customer_b: Заказчик
"""

import argparse
import asyncio
import logging
import secrets
from datetime import date, datetime, timedelta

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

# Регистрация всех моделей (иначе Base.metadata пустой)
import app.core.models_registry  # noqa: F401

from app.core.db import engine, Base
from app.core.security import hash_password

# Импорт моделей
from app.modules.users.models import User, Role, Organization
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.tasks.models import Epic, Task, Subtask, TaskStatus, TaskPriority
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.notifications.models import Notification, NotificationStatus
from app.modules.schedule.models import Schedule
from app.modules.invitations.models import Invitation

# Отключаем SQL-логирование (иначе сидер выводит сотни запросов)
engine.echo = False

# Создаём фабрику async-сессий
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("seed_demo")

DEMO_PASSWORD = "demo-123"  # 8 символов — минимум по валидации


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции (идемпотентные)
# ─────────────────────────────────────────────────────────────

async def get_or_create_role(db: AsyncSession, role_name: str, description: str | None = None) -> Role:
    role = await db.scalar(select(Role).where(Role.name == role_name))
    if role is None:
        role = Role(name=role_name, description=description or f"Роль: {role_name}")
        db.add(role)
        await db.flush()
        logger.info("Создана роль: %s", role_name)
    return role


async def get_or_create_org(
    db: AsyncSession,
    name: str,
    address: str | None = None,
    phone: str | None = None,
    email: str | None = None,
) -> Organization:
    org = await db.scalar(select(Organization).where(Organization.name == name))
    if org is None:
        org = Organization(name=name, address=address, phone=phone, email=email)
        db.add(org)
        await db.flush()
        logger.info("Создана организация: %s", name)
    return org


async def get_or_create_user(
    db: AsyncSession,
    login: str,
    email: str,
    password: str,
    role: Role,
    first_name: str,
    last_name: str,
    middle_name: str | None = None,
    organization_id: int | None = None,
) -> User:
    user = await db.scalar(select(User).where(User.login == login))
    if user is None:
        user = User(
            login=login,
            email=email,
            hashed_password=hash_password(password),
            role_id=role.id,
            first_name=first_name,
            last_name=last_name,
            middle_name=middle_name,
            organization_id=organization_id,
        )
        db.add(user)
        await db.flush()
        logger.info("Создан пользователь: %s (%s)", login, role.name)
    return user


async def get_or_create_project(
    db: AsyncSession,
    name: str,
    organizer_id: int,
    curator_id: int,
    description: str,
    goal: str,
    start_date: date,
    end_date: date,
) -> Project:
    project = await db.scalar(select(Project).where(Project.name == name))
    if project is None:
        project = Project(
            organizer_id=organizer_id,
            curator_id=curator_id,
            name=name,
            description=description,
            goal=goal,
            start_date=start_date,
            end_date=end_date,
        )
        db.add(project)
        await db.flush()
        logger.info("Создан проект: %s", name)
    return project


async def get_or_create_team(
    db: AsyncSession,
    name: str,
    project_id: int,
    member_limit: int = 10,
) -> Team:
    team = await db.scalar(select(Team).where(Team.name == name))
    if team is None:
        team = Team(
            project_id=project_id,
            name=name,
            member_limit=member_limit,
        )
        db.add(team)
        await db.flush()
        logger.info("Создана команда: %s", name)
    return team


async def add_member(
    db: AsyncSession,
    team_id: int,
    user_id: int,
    project_id: int,
    role: str,
) -> TeamMember:
    existing = await db.scalar(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user_id,
        )
    )
    if existing is None:
        member = TeamMember(
            team_id=team_id,
            user_id=user_id,
            project_id=project_id,
            role=role,
        )
        db.add(member)
        await db.flush()
        logger.info("Добавлен участник: user=%d, team=%d, role=%s", user_id, team_id, role)
        return member
    return existing


async def get_or_create_epic(db: AsyncSession, team_id: int, name: str) -> Epic:
    epic = await db.scalar(
        select(Epic).where(Epic.team_id == team_id, Epic.name == name)
    )
    if epic is None:
        epic = Epic(team_id=team_id, name=name)
        db.add(epic)
        await db.flush()
        logger.info("Создан эпик: %s (team=%d)", name, team_id)
    return epic


async def get_or_create_task(
    db: AsyncSession,
    team_id: int,
    epic_id: int,
    name: str,
    assignee_id: int,
    assigner_id: int,
    status: TaskStatus = TaskStatus.NEW,
    priority: TaskPriority = TaskPriority.MEDIUM,
    description: str | None = None,
    tags: str | None = None,
    sprint_id: int | None = None,
    protocol_id: int | None = None,
    deadline: datetime | None = None,
    start_date: date | None = None,
) -> Task:
    task = await db.scalar(
        select(Task).where(Task.team_id == team_id, Task.name == name)
    )
    if task is None:
        if status == TaskStatus.NEW and sprint_id is not None:
            raise ValueError(f"Task {name} has status NEW but sprint_id is set")
        task = Task(
            team_id=team_id,
            epic_id=epic_id,
            name=name,
            description=description,
            status=status,
            priority=priority,
            assignee_id=assignee_id,
            assigner_id=assigner_id,
            tags=tags,
            sprint_id=sprint_id,
            protocol_id=protocol_id,
            deadline=deadline,
            start_date=start_date,
        )
        db.add(task)
        await db.flush()
    return task


async def get_or_create_subtask(
    db: AsyncSession,
    task_id: int,
    name: str,
    is_done: bool = False,
) -> Subtask:
    st = await db.scalar(
        select(Subtask).where(Subtask.task_id == task_id, Subtask.name == name)
    )
    if st is None:
        st = Subtask(task_id=task_id, name=name, is_done=is_done)
        db.add(st)
        await db.flush()
    return st


async def get_or_create_protocol(
    db: AsyncSession,
    team_id: int,
    topic: str,
    meeting_date: datetime,
    current_issues: str | None = None,
    conclusions: str | None = None,
    decisions: str | None = None,
    participant_ids: list[int] | None = None,
) -> Protocol:
    protocol = await db.scalar(
        select(Protocol).where(Protocol.team_id == team_id, Protocol.topic == topic)
    )
    if protocol is None:
        protocol = Protocol(
            team_id=team_id,
            topic=topic,
            meeting_date=meeting_date,
            current_issues=current_issues,
            conclusions=conclusions,
            decisions=decisions,
        )
        db.add(protocol)
        await db.flush()
        logger.info("Создан протокол: %s (team=%d)", topic, team_id)
        for uid in (participant_ids or []):
            pp = await db.scalar(
                select(ProtocolParticipant).where(
                    ProtocolParticipant.protocol_id == protocol.id,
                    ProtocolParticipant.user_id == uid,
                )
            )
            if pp is None:
                db.add(ProtocolParticipant(protocol_id=protocol.id, user_id=uid))
        await db.flush()
    return protocol


async def get_or_create_sprint(
    db: AsyncSession,
    team_id: int,
    name: str,
    start_date: date,
    end_date: date,
    status: SprintStatus = SprintStatus.ACTIVE,
    description: str | None = None,
) -> Sprint:
    sprint = await db.scalar(
        select(Sprint).where(Sprint.team_id == team_id, Sprint.name == name)
    )
    if sprint is None:
        sprint = Sprint(
            team_id=team_id,
            name=name,
            description=description,
            start_date=start_date,
            end_date=end_date,
            status=status,
        )
        db.add(sprint)
        await db.flush()
        logger.info("Создан спринт: %s (team=%d, status=%s)", name, team_id, status.value)
    return sprint


async def get_or_create_notification(
    db: AsyncSession,
    user_id: int,
    text: str,
    status: NotificationStatus = NotificationStatus.NEW,
    created_at: datetime | None = None,
) -> Notification:
    """Создаёт уведомление (идемпотентно по тексту)."""
    notif = await db.scalar(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.text == text,
        )
    )
    if notif is None:
        notif = Notification(
            user_id=user_id,
            text=text,
            status=status,
            created_at=created_at or datetime.utcnow(),
        )
        db.add(notif)
        await db.flush()
    return notif


async def get_or_create_schedule(
    db: AsyncSession,
    user_id: int,
    start_time: datetime,
) -> Schedule:
    """Создаёт слот расписания (start_time кратно часу, duration=1h)."""
    slot = await db.scalar(
        select(Schedule).where(
            Schedule.user_id == user_id,
            Schedule.start_time == start_time,
        )
    )
    if slot is None:
        slot = Schedule(
            user_id=user_id,
            start_time=start_time,
            end_time=start_time + timedelta(hours=1),
        )
        db.add(slot)
        await db.flush()
    return slot


async def get_or_create_invitation(
    db: AsyncSession,
    team_id: int,
    token: str | None = None,
    expires_days: int = 7,
) -> Invitation:
    """Создаёт приглашение в команду. Если есть действующее — возвращает его."""
    # Ищем действующее (не отозванное, не просроченное)
    now = datetime.utcnow()
    inv = await db.scalar(
        select(Invitation).where(
            Invitation.team_id == team_id,
            Invitation.revoked_at.is_(None),
            Invitation.expires_at > now,
        )
    )
    if inv is None:
        # Отзываем старое (если есть), чтобы уникальный индекс позволил вставить новое
        old = await db.scalar(
            select(Invitation).where(
                Invitation.team_id == team_id,
                Invitation.revoked_at.is_(None),
            )
        )
        if old is not None:
            old.revoked_at = now
            await db.flush()
        
        created_at = now
        inv = Invitation(
            team_id=team_id,
            token=token or secrets.token_hex(32),
            created_at=created_at,
            expires_at=created_at + timedelta(days=expires_days),
            revoked_at=None,
        )
        db.add(inv)
        await db.flush()
        logger.info("Создано приглашение для команды %d (token=%s...)", team_id, inv.token[:8])
    return inv


# ─────────────────────────────────────────────────────────────
# Очистка демо-данных (--reset)
# ─────────────────────────────────────────────────────────────

async def reset_demo_data(db: AsyncSession) -> None:
    logger.info("Очистка демо-данных...")
    
    # Сбрасываем FK у admin перед удалением организаций
    await db.execute(
        update(User).where(User.login == "admin").values(organization_id=None)
    )
    
    # Порядок удаления: от зависимых к независимым
    await db.execute(delete(Notification))
    await db.execute(delete(Schedule))
    await db.execute(delete(Invitation))
    await db.execute(delete(Subtask))
    await db.execute(delete(Task))
    await db.execute(delete(Epic))
    await db.execute(delete(ProtocolParticipant))
    await db.execute(delete(Protocol))
    await db.execute(delete(Sprint))
    await db.execute(delete(TeamMember))
    await db.execute(delete(Team))
    await db.execute(delete(Project))
    await db.execute(delete(User).where(User.login != "admin"))
    await db.execute(delete(Organization))
    await db.commit()
    logger.info("Демо-данные очищены")


# ─────────────────────────────────────────────────────────────
# Основной сценарий
# ─────────────────────────────────────────────────────────────

async def seed() -> None:
    async with async_session_maker() as db:
        # ═══════════════════════════════════════════════════════
        # 1. Роли
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 1: Роли ===")
        role_admin = await get_or_create_role(db, "Администратор", "Заводит Организаторов, Кураторов и Заказчиков")
        role_organizer = await get_or_create_role(db, "Организатор", "Создаёт проекты и команды, управляет проектом")
        role_curator = await get_or_create_role(db, "Куратор", "Курирует проект, назначает роли в командах")
        role_student = await get_or_create_role(db, "Студент", "Участник команды, выполняет задачи")
        role_customer = await get_or_create_role(db, "Заказчик", "Заказчик проекта, принимает результаты")

        # ═══════════════════════════════════════════════════════
        # 2. Организации
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 2: Организации ===")
        org_a = await get_or_create_org(
            db, "ИТ-Академия",
            address="г. Москва, ул. Академическая, 1",
            phone="+74951234567",
            email="info@it-academy.ru",
        )
        org_b = await get_or_create_org(
            db, "Университет №5",
            address="г. Санкт-Петербург, пр. Науки, 15",
            phone="+78129876543",
            email="info@univer5.ru",
        )

        # ═══════════════════════════════════════════════════════
        # 3. Пользователи (все с organization_id)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 3: Пользователи ===")
        
        organizer_a = await get_or_create_user(
            db, "organizer_a", "organizer.a@example.com", DEMO_PASSWORD,
            role_organizer, "Анна", "Организаторова", "Ивановна",
            organization_id=org_a.id,
        )
        organizer_b = await get_or_create_user(
            db, "organizer_b", "organizer.b@example.com", DEMO_PASSWORD,
            role_organizer, "Борис", "Организаторов",
            organization_id=org_b.id,
        )
        
        curator_a = await get_or_create_user(
            db, "curator_a", "curator.a@example.com", DEMO_PASSWORD,
            role_curator, "Вера", "Кураторова", "Петровна",
            organization_id=org_a.id,
        )
        curator_b = await get_or_create_user(
            db, "curator_b", "curator.b@example.com", DEMO_PASSWORD,
            role_curator, "Григорий", "Кураторов",
            organization_id=org_b.id,
        )
        
        # Тимлиды — системная роль Студент, в команде teamlead
        teamlead_a1 = await get_or_create_user(
            db, "teamlead_a1", "teamlead.a1@example.com", DEMO_PASSWORD,
            role_student, "Дмитрий", "Тимлидов", "Сергеевич",
            organization_id=org_a.id,
        )
        teamlead_a2 = await get_or_create_user(
            db, "teamlead_a2", "teamlead.a2@example.com", DEMO_PASSWORD,
            role_student, "Елена", "Тимлидова", "Алексеевна",
            organization_id=org_a.id,
        )
        
        # Студенты команды А1 (проект A)
        student_a1 = await get_or_create_user(
            db, "student_a1", "student.a1@example.com", DEMO_PASSWORD,
            role_student, "Жанна", "Студентова", "Викторовна",
            organization_id=org_a.id,
        )
        student_a2 = await get_or_create_user(
            db, "student_a2", "student.a2@example.com", DEMO_PASSWORD,
            role_student, "Захар", "Студентов", "Максимович",
            organization_id=org_a.id,
        )
        student_a3 = await get_or_create_user(
            db, "student_a3", "student.a3@example.com", DEMO_PASSWORD,
            role_student, "Ирина", "Студентова",
            organization_id=org_a.id,
        )
        
        # Студенты команды B1 (проект B)
        student_b1 = await get_or_create_user(
            db, "student_b1", "student.b1@example.com", DEMO_PASSWORD,
            role_student, "Кирилл", "Студентов", "Андреевич",
            organization_id=org_b.id,
        )
        student_b2 = await get_or_create_user(
            db, "student_b2", "student.b2@example.com", DEMO_PASSWORD,
            role_student, "Лилия", "Студентова", "Дмитриевна",
            organization_id=org_b.id,
        )
        
        customer_a = await get_or_create_user(
            db, "customer_a", "customer.a@example.com", DEMO_PASSWORD,
            role_customer, "Михаил", "Заказчиков", "Николаевич",
            organization_id=org_a.id,
        )
        customer_b = await get_or_create_user(
            db, "customer_b", "customer.b@example.com", DEMO_PASSWORD,
            role_customer, "Наталья", "Заказчикова",
            organization_id=org_b.id,
        )

        # ═══════════════════════════════════════════════════════
        # 4. Проекты
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 4: Проекты ===")
        today = date.today()
        project_a = await get_or_create_project(
            db,
            name="Планировщик ПП",
            organizer_id=organizer_a.id,
            curator_id=curator_a.id,
            description="Система управления проектами для студентов",
            goal="Создать удобный инструмент для планирования и отслеживания задач",
            start_date=today - timedelta(days=30),
            end_date=today + timedelta(days=90),
        )
        project_b = await get_or_create_project(
            db,
            name="Система учёта",
            organizer_id=organizer_b.id,
            curator_id=curator_b.id,
            description="Веб-приложение для учёта успеваемости",
            goal="Автоматизировать процесс учёта оценок и посещаемости",
            start_date=today - timedelta(days=15),
            end_date=today + timedelta(days=120),
        )

        # ═══════════════════════════════════════════════════════
        # 5. Команды (2 в проекте A, 1 в проекте B)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 5: Команды ===")
        team_a1 = await get_or_create_team(db, "Команда А1", project_a.id, member_limit=8)
        team_a2 = await get_or_create_team(db, "Команда А2", project_a.id, member_limit=8)
        team_b1 = await get_or_create_team(db, "Команда B1", project_b.id, member_limit=8)

        # Состав команд
        await add_member(db, team_a1.id, teamlead_a1.id, project_a.id, "teamlead")
        await add_member(db, team_a1.id, student_a1.id, project_a.id, "student")
        await add_member(db, team_a1.id, student_a2.id, project_a.id, "student")
        await add_member(db, team_a1.id, student_a3.id, project_a.id, "student")

        await add_member(db, team_a2.id, teamlead_a2.id, project_a.id, "teamlead")

        await add_member(db, team_b1.id, student_b1.id, project_b.id, "student")
        await add_member(db, team_b1.id, student_b2.id, project_b.id, "student")

        # ═══════════════════════════════════════════════════════
        # 6. Спринты
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 6: Спринты ===")
        sprint_a1_active = await get_or_create_sprint(
            db, team_a1.id,
            name="Sprint 1 — MVP",
            start_date=today,
            end_date=today + timedelta(days=7),
            status=SprintStatus.ACTIVE,
            description="Первый спринт: базовый функционал",
        )
        sprint_a1_closed = await get_or_create_sprint(
            db, team_a1.id,
            name="Sprint 0 — Подготовка",
            start_date=today - timedelta(days=14),
            end_date=today - timedelta(days=7),
            status=SprintStatus.CLOSED,
            description="Подготовительный спринт",
        )
        sprint_a2_active = await get_or_create_sprint(
            db, team_a2.id,
            name="Sprint 1 — Прототип",
            start_date=today,
            end_date=today + timedelta(days=14),
            status=SprintStatus.ACTIVE,
            description="Создание прототипа",
        )

        # ═══════════════════════════════════════════════════════
        # 7. Эпики
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 7: Эпики ===")
        epic_a1_backend = await get_or_create_epic(db, team_a1.id, "Backend API")
        epic_a1_frontend = await get_or_create_epic(db, team_a1.id, "Frontend SPA")
        epic_a1_infra = await get_or_create_epic(db, team_a1.id, "Инфраструктура")
        epic_a2_core = await get_or_create_epic(db, team_a2.id, "Ядро системы")
        epic_a2_ui = await get_or_create_epic(db, team_a2.id, "Интерфейс пользователя")
        epic_a2_reports = await get_or_create_epic(db, team_a2.id, "Отчёты и аналитика")

        # ═══════════════════════════════════════════════════════
        # 8. Протоколы
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 8: Протоколы ===")
        protocol_a1_1 = await get_or_create_protocol(
            db, team_a1.id,
            topic="Планирование Sprint 1",
            meeting_date=datetime.combine(today, datetime.min.time()) + timedelta(hours=10),
            current_issues="Определение объёма работ на первый спринт",
            conclusions="Команда готова к началу разработки",
            decisions="Спринт начинается с базовой CRUD-операции над пользователями",
            participant_ids=[teamlead_a1.id, student_a1.id, student_a2.id],
        )
        protocol_a1_2 = await get_or_create_protocol(
            db, team_a1.id,
            topic="Ретроспектива Sprint 0",
            meeting_date=datetime.combine(today - timedelta(days=7), datetime.min.time()) + timedelta(hours=15),
            current_issues="Что получилось, что нет",
            conclusions="Команда освоила базовые инструменты",
            decisions="Добавить еженедельные созвоны",
            participant_ids=[teamlead_a1.id, student_a1.id, student_a2.id, student_a3.id],
        )
        protocol_a2_1 = await get_or_create_protocol(
            db, team_a2.id,
            topic="Kick-off проекта",
            meeting_date=datetime.combine(today - timedelta(days=3), datetime.min.time()) + timedelta(hours=11),
            current_issues="Знакомство команды, обсуждение архитектуры",
            conclusions="Выбран стек: FastAPI + Vue 3",
            decisions="Первый спринт длится 14 дней",
            participant_ids=[teamlead_a2.id],
        )

        # ═══════════════════════════════════════════════════════
        # 9. Задачи (14 задач)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 9: Задачи ===")
        tomorrow = today + timedelta(days=1)
        
        # ─── Команда А1: задачи в спринте (разные статусы для канбана) ───
        task_a1_1 = await get_or_create_task(
            db, team_a1.id, epic_a1_backend.id,
            name="Реализовать аутентификацию",
            assignee_id=student_a1.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.PLANNED,
            priority=TaskPriority.HIGH,
            description="JWT-токены, регистрация, вход",
            tags="backend,auth,critical,из протокола",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
            deadline=datetime.combine(tomorrow, datetime.min.time()),  # дедлайн завтра
        )
        task_a1_2 = await get_or_create_task(
            db, team_a1.id, epic_a1_backend.id,
            name="CRUD для пользователей",
            assignee_id=student_a2.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.MEDIUM,
            description="Создание, чтение, обновление, удаление пользователей",
            tags="backend,users,из протокола",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
        )
        task_a1_3 = await get_or_create_task(
            db, team_a1.id, epic_a1_frontend.id,
            name="Страница входа",
            assignee_id=student_a3.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.IN_REVIEW,  # На проверке
            priority=TaskPriority.MEDIUM,
            description="Форма логина с валидацией",
            tags="frontend,auth,из протокола",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
        )
        task_a1_8 = await get_or_create_task(
            db, team_a1.id, epic_a1_infra.id,
            name="Настройка CI/CD пайплайна",
            assignee_id=student_a1.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.DONE,  # Готово
            priority=TaskPriority.LOW,
            description="GitHub Actions для тестов и деплоя",
            tags="devops,из протокола",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_2.id,
        )
        
        # ─── Команда А1: задачи в бэклоге (NEW, sprint_id=None) ───
        task_a1_4 = await get_or_create_task(
            db, team_a1.id, epic_a1_backend.id,
            name="Модуль протоколов",
            assignee_id=student_a1.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.HIGH,
            description="CRUD для протоколов собраний",
            tags="backend,protocols",
        )
        task_a1_5 = await get_or_create_task(
            db, team_a1.id, epic_a1_infra.id,
            name="Docker-compose для разработки",
            assignee_id=student_a2.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.MEDIUM,
            description="Контейнеризация БД и бэкенда",
            tags="devops,docker",
        )
        task_a1_6 = await get_or_create_task(
            db, team_a1.id, epic_a1_infra.id,
            name="Инициализация проекта",
            assignee_id=teamlead_a1.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.DONE,
            priority=TaskPriority.HIGH,
            description="Создать структуру проекта, настроить окружение",
            tags="setup",
            sprint_id=sprint_a1_closed.id,
        )

        # ─── Команда А2: задачи в спринте ───
        task_a2_1 = await get_or_create_task(
            db, team_a2.id, epic_a2_core.id,
            name="Модели данных",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.PLANNED,
            priority=TaskPriority.HIGH,
            description="Спроектировать схему БД",
            tags="backend,database,из протокола",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        task_a2_2 = await get_or_create_task(
            db, team_a2.id, epic_a2_ui.id,
            name="Макеты интерфейса",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.MEDIUM,
            description="Figma-макеты основных экранов",
            tags="design,ui,из протокола",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        task_a2_5 = await get_or_create_task(
            db, team_a2.id, epic_a2_core.id,
            name="Настройка окружения разработки",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.IN_REVIEW,  # На проверке
            priority=TaskPriority.MEDIUM,
            description="VS Code settings, линтеры, pre-commit",
            tags="devops,из протокола",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        task_a2_6 = await get_or_create_task(
            db, team_a2.id, epic_a2_ui.id,
            name="Базовая структура Vue-проекта",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.DONE,  # Готово
            priority=TaskPriority.HIGH,
            description="Vite + Vue 3 + TypeScript + Pinia",
            tags="frontend,из протокола",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        
        # ─── Команда А2: задачи в бэклоге ───
        task_a2_3 = await get_or_create_task(
            db, team_a2.id, epic_a2_reports.id,
            name="Экспорт в PDF",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.LOW,
            description="Генерация PDF-отчётов",
            tags="backend,reports",
        )
        task_a2_4 = await get_or_create_task(
            db, team_a2.id, epic_a2_core.id,
            name="Система ролей",
            assignee_id=teamlead_a2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.HIGH,
            description="RBAC с матрицей прав",
            tags="backend,auth",
        )

        # ═══════════════════════════════════════════════════════
        # 10. Подзадачи (14 штук)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 10: Подзадачи ===")
        await get_or_create_subtask(db, task_a1_1.id, "Схема User", is_done=True)
        await get_or_create_subtask(db, task_a1_1.id, "Эндпоинт /register")
        await get_or_create_subtask(db, task_a1_1.id, "Эндпоинт /login")
        await get_or_create_subtask(db, task_a1_1.id, "JWT middleware")

        await get_or_create_subtask(db, task_a1_2.id, "GET /users", is_done=True)
        await get_or_create_subtask(db, task_a1_2.id, "POST /users")
        await get_or_create_subtask(db, task_a1_2.id, "PATCH /users/{id}")
        await get_or_create_subtask(db, task_a1_2.id, "DELETE /users/{id}")

        await get_or_create_subtask(db, task_a1_3.id, "Компонент LoginForm")
        await get_or_create_subtask(db, task_a1_3.id, "Валидация полей")
        await get_or_create_subtask(db, task_a1_3.id, "Обработка ошибок API")

        await get_or_create_subtask(db, task_a2_1.id, "ER-диаграмма", is_done=True)
        await get_or_create_subtask(db, task_a2_1.id, "SQLAlchemy модели")
        await get_or_create_subtask(db, task_a2_1.id, "Миграции Alembic")

        # ═══════════════════════════════════════════════════════
        # 11. Уведомления (4 для student_a1)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 11: Уведомления ===")
        now = datetime.utcnow()
        await get_or_create_notification(
            db, student_a1.id,
            text=f"Вы назначены исполнителем задачи '{task_a1_1.name}'",
            status=NotificationStatus.NEW,
            created_at=now - timedelta(hours=2),
        )
        await get_or_create_notification(
            db, student_a1.id,
            text=f"Задача '{task_a1_2.name}' изменена Тимлидовым Д.С.",
            status=NotificationStatus.READ,
            created_at=now - timedelta(days=1),
        )
        await get_or_create_notification(
            db, student_a1.id,
            text=f"Новый протокол: '{protocol_a1_1.topic}'",
            status=NotificationStatus.NEW,
            created_at=now - timedelta(days=2),
        )
        await get_or_create_notification(
            db, student_a1.id,
            text=f"Спринт '{sprint_a1_active.name}' создан",
            status=NotificationStatus.READ,
            created_at=now - timedelta(days=3),
        )

        # ═══════════════════════════════════════════════════════
        # 12. Слоты расписания (4 для student_a1 на ближайшую неделю)
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 12: Слоты расписания ===")
        # CHECK: минуты = 0, длительность = 1 час
        schedule_slots = [
            datetime.combine(tomorrow, datetime.min.time().replace(hour=10)),   # завтра 10:00
            datetime.combine(tomorrow, datetime.min.time().replace(hour=14)),   # завтра 14:00
            datetime.combine(tomorrow + timedelta(days=1), datetime.min.time().replace(hour=11)),  # послезавтра 11:00
            datetime.combine(tomorrow + timedelta(days=2), datetime.min.time().replace(hour=16)),  # через 3 дня 16:00
        ]
        for slot_start in schedule_slots:
            await get_or_create_schedule(db, student_a1.id, slot_start)
            logger.info("Слот расписания: %s - %s", slot_start, slot_start + timedelta(hours=1))

        # ═══════════════════════════════════════════════════════
        # 13. Приглашение для команды A1
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 13: Приглашение ===")
        invitation = await get_or_create_invitation(db, team_a1.id, expires_days=7)
        
        # ═══════════════════════════════════════════════════════
        # 14. Финальный коммит
        # ═══════════════════════════════════════════════════════
        await db.commit()
        logger.info("=== Все демо-данные успешно созданы ===")

    # Вывод таблицы доступов
    print("\n" + "=" * 100)
    print("ДЕМО-ДОСТУПЫ (пароль для всех: demo-123, кроме admin)")
    print("=" * 100)
    print(f"{'Логин':<20} {'Системная роль':<15} {'Роль в команде':<20} {'Проект':<20} {'Email':<35}")
    print("-" * 100)
    users_info = [
        ("admin", "Администратор", "—", "—", "admin@example.com"),
        ("organizer_a", "Организатор", "—", "Планировщик ПП", "organizer.a@example.com"),
        ("organizer_b", "Организатор", "—", "Система учёта", "organizer.b@example.com"),
        ("curator_a", "Куратор", "—", "Планировщик ПП", "curator.a@example.com"),
        ("curator_b", "Куратор", "—", "Система учёта", "curator.b@example.com"),
        ("teamlead_a1", "Студент", "teamlead (А1)", "Планировщик ПП", "teamlead.a1@example.com"),
        ("teamlead_a2", "Студент", "teamlead (А2)", "Планировщик ПП", "teamlead.a2@example.com"),
        ("student_a1", "Студент", "student (А1)", "Планировщик ПП", "student.a1@example.com"),
        ("student_a2", "Студент", "student (А1)", "Планировщик ПП", "student.a2@example.com"),
        ("student_a3", "Студент", "student (А1)", "Планировщик ПП", "student.a3@example.com"),
        ("student_b1", "Студент", "student (B1)", "Система учёта", "student.b1@example.com"),
        ("student_b2", "Студент", "student (B1)", "Система учёта", "student.b2@example.com"),
        ("customer_a", "Заказчик", "—", "Планировщик ПП", "customer.a@example.com"),
        ("customer_b", "Заказчик", "—", "Система учёта", "customer.b@example.com"),
    ]
    for login, sys_role, team_role, project, email in users_info:
        print(f"{login:<20} {sys_role:<15} {team_role:<20} {project:<20} {email:<35}")
    print("=" * 100)
    print(f"Приглашение для команды A1: {invitation.token}")
    print(f"Срок действия: до {invitation.expires_at.strftime('%Y-%m-%d %H:%M')}")
    print("Примечание: admin создаётся через bootstrap_admin.py (пароль из .env)")
    print("=" * 100 + "\n")


# ─────────────────────────────────────────────────────────────
# Точка входа
# ─────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Seed демо-данных для разработки")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Сначала удалить все демо-данные",
    )
    args = parser.parse_args()

    async def run():
        # Таблицы должны быть созданы через Alembic: alembic upgrade head
        # Сидер НЕ создаёт таблицы напрямую (иначе Alembic упадёт с "relation already exists")
        if args.reset:
            async with async_session_maker() as db:
                await reset_demo_data(db)
        await seed()
        # Освобождаем соединения (иначе на Windows с asyncpg возможны предупреждения)
        await engine.dispose()

    asyncio.run(run())


if __name__ == "__main__":
    main()