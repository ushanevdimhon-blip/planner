"""
Seed-скрипт для заполнения локальной БД демо-данными.

Создаёт реалистичную среду разработки:
- 5 системных ролей (Администратор, Организатор, Куратор, Студент, Заказчик)
- 2 организации, 2 проекта, 2 команды
- 14 пользователей всех ролей (пароль: demo1234)
- 6 эпиков, 11 задач, 12 подзадач
- 3 протокола с участниками
- 3 спринта (2 активных + 1 закрытый)

Идемпотентен: повторный запуск не создаёт дубликаты.
Флаг --reset сначала очищает демо-данные.

Запуск:
    cd backend
    python -m scripts.seed_demo
    python -m scripts.seed_demo --reset

Архитектура ролей:
    - Системные роли (таблица roles): определяют базовые права
    - Роль в команде (team_members.role): определяет права внутри команды
    - "Тимлид" — это роль в команде, НЕ системная роль
    - Тимлиды имеют системную роль "Студент" и роль "teamlead" в команде
"""

import argparse
import asyncio
import logging
from datetime import date, datetime, timedelta

from passlib.context import CryptContext
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.db import engine, Base

from app.modules.users.models import User, Role, Organization
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.tasks.models import Epic, Task, Subtask, TaskStatus, TaskPriority
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.notifications.models import Notification
from app.modules.schedule.models import Schedule
from app.modules.invitations.models import Invitation

# Создаём фабрику async-сессий
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("seed_demo")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

DEMO_PASSWORD = "demo-123"  # 8 символов — минимум по валидации


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции (идемпотентные)
# ─────────────────────────────────────────────────────────────

async def get_or_create_role(db: AsyncSession, role_name: str, description: str | None = None) -> Role:
    """Находит роль по имени, создаёт если нет."""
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
    """Создаёт пользователя, если ещё нет (по login)."""
    user = await db.scalar(select(User).where(User.login == login))
    if user is None:
        user = User(
            login=login,
            email=email,
            hashed_password=pwd_context.hash(password),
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
    """Добавляет участника в команду (идемпотентно).
    
    role — строка: 'teamlead', 'student' и т.д. (роль внутри команды)
    """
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
    """Создаёт задачу. Учитывает CHECK ck_tasks_new_without_sprint."""
    task = await db.scalar(
        select(Task).where(Task.team_id == team_id, Task.name == name)
    )
    if task is None:
        # CHECK: если status=NEW, то sprint_id должен быть NULL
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


# ─────────────────────────────────────────────────────────────
# Очистка демо-данных (--reset)
# ─────────────────────────────────────────────────────────────

async def reset_demo_data(db: AsyncSession) -> None:
    """Удаляет все демо-данные (кроме ролей и администратора)."""
    logger.info("Очистка демо-данных...")
    
    # Сбрасываем FK у admin перед удалением организаций
    # (admin остаётся, и у него может быть organization_id)
    await db.execute(
        update(User).where(User.login == "admin").values(organization_id=None)
    )
    
    # Порядок удаления: от зависимых к независимым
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
    """Создаёт все демо-данные."""
    async with async_session_maker() as db:
        # ═══════════════════════════════════════════════════════
        # 1. Роли (системные, без Тимлида!)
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
        # 3. Пользователи
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 3: Пользователи ===")
        
        # Организаторы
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
        
        # Кураторы
        curator_a = await get_or_create_user(
            db, "curator_a", "curator.a@example.com", DEMO_PASSWORD,
            role_curator, "Вера", "Кураторова", "Петровна",
        )
        curator_b = await get_or_create_user(
            db, "curator_b", "curator.b@example.com", DEMO_PASSWORD,
            role_curator, "Григорий", "Кураторов",
        )
        
        # Тимлиды — СИСТЕМНАЯ РОЛЬ "Студент", в команде будут "teamlead"
        teamlead_a1 = await get_or_create_user(
            db, "teamlead_a1", "teamlead.a1@example.com", DEMO_PASSWORD,
            role_student, "Дмитрий", "Тимлидов", "Сергеевич",
        )
        teamlead_a2 = await get_or_create_user(
            db, "teamlead_a2", "teamlead.a2@example.com", DEMO_PASSWORD,
            role_student, "Елена", "Тимлидова", "Алексеевна",
        )
        
        # Студенты
        student_a1 = await get_or_create_user(
            db, "student_a1", "student.a1@example.com", DEMO_PASSWORD,
            role_student, "Жанна", "Студентова", "Викторовна",
        )
        student_a2 = await get_or_create_user(
            db, "student_a2", "student.a2@example.com", DEMO_PASSWORD,
            role_student, "Захар", "Студентов", "Максимович",
        )
        student_a3 = await get_or_create_user(
            db, "student_a3", "student.a3@example.com", DEMO_PASSWORD,
            role_student, "Ирина", "Студентова",
        )
        student_b1 = await get_or_create_user(
            db, "student_b1", "student.b1@example.com", DEMO_PASSWORD,
            role_student, "Кирилл", "Студентов", "Андреевич",
        )
        student_b2 = await get_or_create_user(
            db, "student_b2", "student.b2@example.com", DEMO_PASSWORD,
            role_student, "Лилия", "Студентова", "Дмитриевна",
        )
        
        # Заказчики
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
        # 5. Команды
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 5: Команды ===")
        team_a1 = await get_or_create_team(db, "Команда А1", project_a.id, member_limit=8)
        team_a2 = await get_or_create_team(db, "Команда А2", project_a.id, member_limit=8)

        # Состав команд
        # Тимлиды имеют роль 'teamlead' в команде (не системную!)
        await add_member(db, team_a1.id, teamlead_a1.id, project_a.id, "teamlead")
        await add_member(db, team_a1.id, student_a1.id, project_a.id, "student")
        await add_member(db, team_a1.id, student_a2.id, project_a.id, "student")
        await add_member(db, team_a1.id, student_a3.id, project_a.id, "student")

        await add_member(db, team_a2.id, teamlead_a2.id, project_a.id, "teamlead")
        await add_member(db, team_a2.id, student_b1.id, project_a.id, "student")
        await add_member(db, team_a2.id, student_b2.id, project_a.id, "student")

        # ═══════════════════════════════════════════════════════
        # 6. Спринты
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 6: Спринты ===")
        # Активный спринт для team_a1
        sprint_a1_active = await get_or_create_sprint(
            db, team_a1.id,
            name="Sprint 1 — MVP",
            start_date=today,
            end_date=today + timedelta(days=7),
            status=SprintStatus.ACTIVE,
            description="Первый спринт: базовый функционал",
        )
        # Закрытый спринт для team_a1
        sprint_a1_closed = await get_or_create_sprint(
            db, team_a1.id,
            name="Sprint 0 — Подготовка",
            start_date=today - timedelta(days=14),
            end_date=today - timedelta(days=7),
            status=SprintStatus.CLOSED,
            description="Подготовительный спринт",
        )
        # Активный спринт для team_a2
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
        # Команда А1
        epic_a1_backend = await get_or_create_epic(db, team_a1.id, "Backend API")
        epic_a1_frontend = await get_or_create_epic(db, team_a1.id, "Frontend SPA")
        epic_a1_infra = await get_or_create_epic(db, team_a1.id, "Инфраструктура")
        # Команда А2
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
            participant_ids=[teamlead_a2.id, student_b1.id, student_b2.id],
        )

        # ═══════════════════════════════════════════════════════
        # 9. Задачи
        # ═══════════════════════════════════════════════════════
        logger.info("=== Шаг 9: Задачи ===")
        
        # ─── Команда А1: задачи в спринте (PLANNED) ───
        # CHECK ck_tasks_new_without_sprint: NEW не может быть в спринте
        # Поэтому задачи в спринте имеют статус PLANNED или IN_PROGRESS
        task_a1_1 = await get_or_create_task(
            db, team_a1.id, epic_a1_backend.id,
            name="Реализовать аутентификацию",
            assignee_id=student_a1.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.PLANNED,
            priority=TaskPriority.HIGH,
            description="JWT-токены, регистрация, вход",
            tags="backend,auth,critical",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
            deadline=datetime.combine(today + timedelta(days=5), datetime.min.time()),
        )
        task_a1_2 = await get_or_create_task(
            db, team_a1.id, epic_a1_backend.id,
            name="CRUD для пользователей",
            assignee_id=student_a2.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.MEDIUM,
            description="Создание, чтение, обновление, удаление пользователей",
            tags="backend,users",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
        )
        task_a1_3 = await get_or_create_task(
            db, team_a1.id, epic_a1_frontend.id,
            name="Страница входа",
            assignee_id=student_a3.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.PLANNED,
            priority=TaskPriority.MEDIUM,
            description="Форма логина с валидацией",
            tags="frontend,auth",
            sprint_id=sprint_a1_active.id,
            protocol_id=protocol_a1_1.id,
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
            name="Настроить CI/CD",
            assignee_id=student_a2.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.LOW,
            description="GitHub Actions для тестов и деплоя",
            tags="devops",
        )
        task_a1_6 = await get_or_create_task(
            db, team_a1.id, epic_a1_infra.id,
            name="Docker-compose для разработки",
            assignee_id=student_a3.id,
            assigner_id=teamlead_a1.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.MEDIUM,
            description="Контейнеризация БД и бэкенда",
            tags="devops,docker",
        )
        
        # ─── Команда А1: закрытая задача в спринте (DONE) ───
        task_a1_7 = await get_or_create_task(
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
            assignee_id=student_b1.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.PLANNED,
            priority=TaskPriority.HIGH,
            description="Спроектировать схему БД",
            tags="backend,database",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        task_a2_2 = await get_or_create_task(
            db, team_a2.id, epic_a2_ui.id,
            name="Макеты интерфейса",
            assignee_id=student_b2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.MEDIUM,
            description="Figma-макеты основных экранов",
            tags="design,ui",
            sprint_id=sprint_a2_active.id,
            protocol_id=protocol_a2_1.id,
        )
        
        # ─── Команда А2: задачи в бэклоге ───
        task_a2_3 = await get_or_create_task(
            db, team_a2.id, epic_a2_reports.id,
            name="Экспорт в PDF",
            assignee_id=student_b1.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.LOW,
            description="Генерация PDF-отчётов",
            tags="backend,reports",
        )
        task_a2_4 = await get_or_create_task(
            db, team_a2.id, epic_a2_core.id,
            name="Система ролей",
            assignee_id=student_b2.id,
            assigner_id=teamlead_a2.id,
            status=TaskStatus.NEW,
            priority=TaskPriority.HIGH,
            description="RBAC с матрицей прав",
            tags="backend,auth",
        )

        # ═══════════════════════════════════════════════════════
        # 10. Подзадачи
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
        # 11. Финальный коммит
        # ═══════════════════════════════════════════════════════
        await db.commit()
        logger.info("=== Все демо-данные успешно созданы ===")

    # Вывод таблицы доступов
    print("\n" + "=" * 70)
    print("ДЕМО-ДОСТУПЫ (пароль для всех: demo1234, кроме admin)")
    print("=" * 70)
    print(f"{'Логин':<20} {'Роль (системная)':<20} {'Роль в команде':<15} {'Email':<35}")
    print("-" * 100)
    users_info = [
        ("admin", "Администратор", "—", "admin@example.com", "admin123"),
        ("organizer_a", "Организатор", "—", "organizer.a@example.com", DEMO_PASSWORD),
        ("organizer_b", "Организатор", "—", "organizer.b@example.com", DEMO_PASSWORD),
        ("curator_a", "Куратор", "—", "curator.a@example.com", DEMO_PASSWORD),
        ("curator_b", "Куратор", "—", "curator.b@example.com", DEMO_PASSWORD),
        ("teamlead_a1", "Студент", "teamlead (А1)", "teamlead.a1@example.com", DEMO_PASSWORD),
        ("teamlead_a2", "Студент", "teamlead (А2)", "teamlead.a2@example.com", DEMO_PASSWORD),
        ("student_a1", "Студент", "student (А1)", "student.a1@example.com", DEMO_PASSWORD),
        ("student_a2", "Студент", "student (А1)", "student.a2@example.com", DEMO_PASSWORD),
        ("student_a3", "Студент", "student (А1)", "student.a3@example.com", DEMO_PASSWORD),
        ("student_b1", "Студент", "student (А2)", "student.b1@example.com", DEMO_PASSWORD),
        ("student_b2", "Студент", "student (А2)", "student.b2@example.com", DEMO_PASSWORD),
        ("customer_a", "Заказчик", "—", "customer.a@example.com", DEMO_PASSWORD),
        ("customer_b", "Заказчик", "—", "customer.b@example.com", DEMO_PASSWORD),
    ]
    for login, sys_role, team_role, email, password in users_info:
        print(f"{login:<20} {sys_role:<20} {team_role:<15} {email:<35}")
    print("=" * 100)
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
        # Создаём таблицы, если их нет (на случай пустой БД)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        if args.reset:
            async with async_session_maker() as db:
                await reset_demo_data(db)
        await seed()

    asyncio.run(run())


if __name__ == "__main__":
    main()