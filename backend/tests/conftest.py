from dataclasses import dataclass
from datetime import date

import pytest
import pytest_asyncio
from fastapi import APIRouter, Depends
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import NullPool
from sqlalchemy import select, text

from app.modules.users.models import User, Role, Organization      # noqa: F401
from app.modules.projects.models import Project                    # noqa: F401
from app.modules.teams.models import Team, TeamMember              # noqa: F401
from app.modules.tasks.models import Epic, Task, Subtask           # noqa: F401
from app.modules.invitations.models import Invitation              # noqa: F401
from app.modules.sprints.models import Sprint                      # noqa: F401
from app.modules.protocols.models import Protocol                  # noqa: F401
from app.modules.notifications.models import NotificationStatus, Notification # noqa: F401
from app.modules.schedule.models import Schedule                   # noqa: F401
from app.modules.protocols.models import Protocol, ProtocolParticipant  # noqa: F401

from app.main import app
from app.core.db import get_db, Base
from app.core.dependencies import get_current_user
from app.core.permissions import Action, require, require_in
from app.core.security import hash_password
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import User
from app.core.config import settings

from app.modules.users.models import Organization, Role as RoleRow

# Укажите здесь URL ВАШЕЙ ТЕСТОВОЙ базы данных PostgreSQL
# Драйвер обязательно должен быть asyncpg
TEST_DATABASE_URL = settings.TEST_DATABASE_URL

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=NullPool
)

# Фабрика сессий для тестов
TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture
def session_factory():
    """Фабрика обычных сессий, каждая со своим соединением. Нужна тестам с реальными
    коммитами и конкуренцией (db_session держит всё в одной откатываемой транзакции)."""
    return TestingSessionLocal


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_db():
    """Создает все таблицы перед запуском тестов и удаляет после."""
    async with test_engine.begin() as conn:
        # Если база не пустая, можно делать drop_all перед create_all
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


@pytest_asyncio.fixture
async def db_session():
    """
    Фикстура изоляции тестов.
    Открывает соединение, запускает транзакцию и делает ROLLBACK после теста.
    """
    connection = await test_engine.connect()
    transaction = await connection.begin()

    # Привязываем сессию к текущему соединению
    session = TestingSessionLocal(bind=connection)

    yield session

    # Откатываем все изменения, сделанные в рамках этого теста
    await session.close()
    await transaction.rollback()
    await connection.close()


@pytest_asyncio.fixture
async def client(db_session):
    """Клиент FastAPI с подмененной зависимостью БД."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session):
    """Создает тестового пользователя."""
    user = User(
        login="testuser",
        hashed_password=hash_password("testpassword123"),
        email="test@example.com",
        last_name="Иванов",
        first_name="Иван",
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


# ---------------------------------------------------------------------------
# Права и видимость данных
# ---------------------------------------------------------------------------

# Названия ролей как в справочнике РОЛЬ (сид миграции). Должны совпадать с ROLE_BY_NAME
ROLE_NAMES = ["Администратор", "Организатор", "Куратор", "Студент", "Заказчик"]


@pytest_asyncio.fixture
async def db(db_session):
    """Короткий алиас для db_session."""
    return db_session


@dataclass
class World:
    """Два проекта; в проекте A две команды.
    project A: curator_a, команда A1 (teamlead_a1, student_a1), команда A2 (student_a2)
    project B: curator_b, команда B1 (student_b1)
    Остальные: admin, organizer, customer.
    """
    users: dict
    project_a: Project
    project_b: Project
    team_a1: Team
    team_a2: Team
    team_b1: Team


@pytest_asyncio.fixture
async def world(db_session) -> World:
    db = db_session
    roles = {}
    for name in ROLE_NAMES:
        row = (await db.execute(select(RoleRow).where(RoleRow.name == name))).scalar_one_or_none()
        if row is None:
            row = RoleRow(name=name)
            db.add(row)
        roles[name] = row
    org = Organization(name="Тестовая организация")
    db.add(org)
    await db.flush()

    def make(login: str, role: str) -> User:
        u = User(
            login=login,
            hashed_password=hash_password("testpassword123"),
            email=f"{login}@example.com",
            last_name=login,
            first_name=login,
            role_id=roles[role].id,
            organization_id=org.id,
        )
        db.add(u)
        return u

    users = {
        "admin": make("admin", "Администратор"),
        "organizer": make("organizer", "Организатор"),
        "customer": make("customer", "Заказчик"),
        "curator_a": make("curator_a", "Куратор"),
        "curator_b": make("curator_b", "Куратор"),
        "teamlead_a1": make("teamlead_a1", "Студент"),
        "student_a1": make("student_a1", "Студент"),
        "student_a2": make("student_a2", "Студент"),
        "student_b1": make("student_b1", "Студент"),
        "student_new": make("student_new", "Студент"),   # зарегистрирован, в команде не состоит
    }
    await db.flush()

    dates = dict(start_date=date(2026, 9, 1), end_date=date(2026, 12, 31))
    pa = Project(name="A", organizer_id=users["organizer"].id,
                 curator_id=users["curator_a"].id, **dates)
    pb = Project(name="B", organizer_id=users["organizer"].id,
                 curator_id=users["curator_b"].id, **dates)
    db.add_all([pa, pb])
    await db.flush()

    a1 = Team(project_id=pa.id, name="A1", member_limit=5)
    a2 = Team(project_id=pa.id, name="A2", member_limit=5)
    b1 = Team(project_id=pb.id, name="B1", member_limit=5)
    db.add_all([a1, a2, b1])
    await db.flush()

    for user_key, team, project, role in [
        ("teamlead_a1", a1, pa, "teamlead"),
        ("student_a1", a1, pa, "student"),
        ("student_a2", a2, pa, "student"),
        ("student_b1", b1, pb, "student"),
    ]:
        db.add(TeamMember(user_id=users[user_key].id, team_id=team.id,
                          project_id=project.id, role=role))
    await db.flush()

    # user.role должен быть загружен: lazy-load в async-сессии не работает
    for u in users.values():
        await db.refresh(u, ["role"])
    return World(users, pa, pb, a1, a2, b1)


def _probe_router() -> APIRouter:
    """Тестовые маршруты: проверяют только зависимости прав, без бизнес-логики."""
    r = APIRouter(prefix="/_probe")

    @r.get("/teams/{team_id}/sprint-close")
    async def sprint_close(ctx=Depends(require_in(Action.SPRINT_CLOSE, team_param="team_id"))):
        return {"role": ctx.role}

    @r.get("/teams/{team_id}/task-write")
    async def task_write(ctx=Depends(require_in(Action.TASK_WRITE, team_param="team_id"))):
        return {"role": ctx.role}

    @r.get("/teams/{team_id}/protocol-write")
    async def protocol_write(ctx=Depends(require_in(Action.PROTOCOL_WRITE, team_param="team_id"))):
        return {"role": ctx.role}

    @r.get("/teams/{team_id}/kanban-configure")
    async def kanban_configure(ctx=Depends(require_in(Action.KANBAN_CONFIGURE, team_param="team_id"))):
        return {"role": ctx.role}

    @r.get("/invite-accept")
    async def invite_accept(user=Depends(require(Action.INVITE_ACCEPT))):
        return {"user": user.login}

    @r.get("/teams/{team_id}/enter")
    async def enter(ctx=Depends(require_in(Action.WORKSPACE_ENTER, team_param="team_id"))):
        return {"role": ctx.role}

    @r.get("/projects/{project_id}/view")
    async def view(ctx=Depends(require_in(Action.PROJECT_VIEW, project_param="project_id"))):
        return {"role": ctx.role}

    @r.get("/projects/{project_id}/teams")
    async def teams(ctx=Depends(require_in(Action.TEAM_LIST, project_param="project_id"))):
        return {"role": ctx.role}

    return r


@pytest.fixture(scope="session", autouse=True)
def install_probe_routes():
    """Подключает тестовые маршруты к глобальному app один раз за сессию."""
    app.include_router(_probe_router())
    yield
    app.router.routes[:] = [
        r for r in app.router.routes if not getattr(r, "path", "").startswith("/_probe")
    ]


@pytest_asyncio.fixture
async def client_for(db_session, world):
    """client_for("curator_a") возвращает клиент, который ходит от имени этого пользователя
    (get_current_user подменяется, JWT не нужен)."""
    clients: list[AsyncClient] = []

    async def override_get_db():
        yield db_session

    async def factory(user_key: str) -> AsyncClient:
        user = world.users[user_key]
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = lambda: user
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        clients.append(client)
        return client

    yield factory

    for c in clients:
        await c.aclose()
    app.dependency_overrides.clear()
