"""Конкурентные сценарии принятия приглашений (№46).

Обычные тесты работают в одной откатываемой транзакции и гонку воспроизвести не могут.
Здесь каждая попытка идёт в своей сессии и своём соединении, данные коммитятся по-настоящему,
поэтому фикстура committed_world сама удаляет всё, что создала.
"""
import asyncio
import uuid
from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select

from app.core.exceptions import ConflictError, GoneError
from app.modules.invitations import service
from app.modules.invitations.models import Invitation
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import Organization, Role as RoleRow, User

pytestmark = pytest.mark.asyncio


class Fixture:
    """Идентификаторы созданных данных."""
    def __init__(self):
        self.user_ids: list[int] = []
        self.role_id = self.org_id = self.organizer_id = self.project_id = None
        self.team_ids: list[int] = []
        self.tokens: dict[int, str] = {}


@pytest_asyncio.fixture
async def make_world(session_factory):
    """make_world(students=N, teams=[limit, ...]) создаёт проект с командами и N студентами."""
    created = Fixture()

    async def build(students: int, limits: list[int]) -> Fixture:
        suffix = uuid.uuid4().hex[:8]
        async with session_factory() as s:
            role = RoleRow(name=f"race-{suffix}")
            org = Organization(name=f"race-org-{suffix}")
            s.add_all([role, org])
            await s.flush()
            created.role_id, created.org_id = role.id, org.id

            def user(login):
                return User(
                    login=f"{login}-{suffix}", email=f"{login}-{suffix}@example.com",
                    hashed_password="x", last_name=login, first_name=login,
                    role_id=role.id, organization_id=org.id,
                )

            organizer = user("organizer")
            students_ = [user(f"student{i}") for i in range(students)]
            s.add_all([organizer, *students_])
            await s.flush()
            created.organizer_id = organizer.id
            created.user_ids = [organizer.id, *[u.id for u in students_]]

            project = Project(
                name=f"race-{suffix}", organizer_id=organizer.id,
                start_date=date(2026, 9, 1), end_date=date(2026, 12, 31),
            )
            s.add(project)
            await s.flush()
            created.project_id = project.id

            for i, limit in enumerate(limits):
                team = Team(project_id=project.id, name=f"T{i}-{suffix}", member_limit=limit)
                s.add(team)
                await s.flush()
                created.team_ids.append(team.id)
                _, invite, _ = await service.get_or_issue(s, team.id)
                created.tokens[team.id] = invite.token
            await s.commit()
        return created

    yield build

    # очистка: порядок обратный зависимостям
    async with session_factory() as s:
        if created.team_ids:
            await s.execute(delete(TeamMember).where(TeamMember.team_id.in_(created.team_ids)))
            await s.execute(delete(Invitation).where(Invitation.team_id.in_(created.team_ids)))
            await s.execute(delete(Team).where(Team.id.in_(created.team_ids)))
        if created.project_id:
            await s.execute(delete(Project).where(Project.id == created.project_id))
        if created.user_ids:
            await s.execute(delete(User).where(User.id.in_(created.user_ids)))
        if created.org_id:
            await s.execute(delete(Organization).where(Organization.id == created.org_id))
        if created.role_id:
            await s.execute(delete(RoleRow).where(RoleRow.id == created.role_id))
        await s.commit()


async def _accept(session_factory, token: str, user_id: int) -> str:
    """Одна попытка принятия в собственной сессии; возвращает исход."""
    async with session_factory() as s:
        user = await s.get(User, user_id)
        try:
            await service.accept_invite(s, token, user)
            await s.commit()
            return "ok"
        except ConflictError:
            await s.rollback()
            return "conflict"
        except GoneError:
            await s.rollback()
            return "gone"


async def _members(session_factory, team_id: int) -> int:
    async with session_factory() as s:
        return await s.scalar(
            select(func.count()).select_from(TeamMember).where(TeamMember.team_id == team_id)
        )


# ---------------------------------------------------------------------------

@pytest.mark.parametrize("attempt", range(5))  # стабильность: сценарий повторяется
async def test_last_seats_are_never_oversold(session_factory, make_world, attempt):
    """6 студентов одновременно принимают ссылку команды на 2 места: войдут ровно двое."""
    w = await make_world(students=6, limits=[2])
    team_id = w.team_ids[0]
    students = w.user_ids[1:]

    results = await asyncio.gather(
        *(_accept(session_factory, w.tokens[team_id], uid) for uid in students)
    )

    assert sorted(results) == ["conflict"] * 4 + ["ok"] * 2
    assert await _members(session_factory, team_id) == 2


async def test_single_last_seat(session_factory, make_world):
    w = await make_world(students=2, limits=[1])
    team_id = w.team_ids[0]
    results = await asyncio.gather(
        *(_accept(session_factory, w.tokens[team_id], uid) for uid in w.user_ids[1:])
    )
    assert sorted(results) == ["conflict", "ok"]
    assert await _members(session_factory, team_id) == 1


async def test_double_click_same_user_joins_once(session_factory, make_world):
    """Два одновременных запроса одного пользователя на одну ссылку."""
    w = await make_world(students=1, limits=[5])
    team_id, user_id = w.team_ids[0], w.user_ids[1]
    results = await asyncio.gather(
        *(_accept(session_factory, w.tokens[team_id], user_id) for _ in range(2))
    )
    assert sorted(results) == ["conflict", "ok"]
    assert await _members(session_factory, team_id) == 1


async def test_same_user_two_teams_of_one_project(session_factory, make_world):
    """Один пользователь одновременно принимает ссылки двух команд одного проекта.
    Блокировки у команд разные, поэтому защищает уникальность (project_id, user_id)."""
    w = await make_world(students=1, limits=[5, 5])
    user_id = w.user_ids[1]
    results = await asyncio.gather(
        *(_accept(session_factory, w.tokens[team_id], user_id) for team_id in w.team_ids)
    )
    assert sorted(results) == ["conflict", "ok"]
    total = sum([await _members(session_factory, t) for t in w.team_ids])
    assert total == 1


async def test_reissue_racing_with_accept(session_factory, make_world):
    """Принятие по старой ссылке одновременно с перевыпуском: результат зависит от того,
    кто первым получил блокировку, но состояние всегда согласовано."""
    w = await make_world(students=1, limits=[5])
    team_id, user_id = w.team_ids[0], w.user_ids[1]
    old_token = w.tokens[team_id]

    async def do_reissue():
        async with session_factory() as s:
            await service.reissue(s, team_id)
            await s.commit()

    outcome, _ = await asyncio.gather(_accept(session_factory, old_token, user_id), do_reissue())

    assert outcome in ("ok", "gone")
    assert await _members(session_factory, team_id) == (1 if outcome == "ok" else 0)
    async with session_factory() as s:
        unrevoked = await s.scalar(
            select(func.count()).select_from(Invitation)
            .where(Invitation.team_id == team_id, Invitation.revoked_at.is_(None))
        )
    assert unrevoked == 1  # действующая ссылка всегда ровно одна


async def test_two_reissues_at_once_keep_one_active_link(session_factory, make_world):
    w = await make_world(students=0, limits=[5])
    team_id = w.team_ids[0]

    async def do_reissue():
        async with session_factory() as s:
            await service.reissue(s, team_id)
            await s.commit()

    await asyncio.gather(do_reissue(), do_reissue())
    async with session_factory() as s:
        unrevoked = await s.scalar(
            select(func.count()).select_from(Invitation)
            .where(Invitation.team_id == team_id, Invitation.revoked_at.is_(None))
        )
    assert unrevoked == 1
