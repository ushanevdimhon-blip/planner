"""Фильтры видимости: списки проектов и команд по ролям."""
import pytest

pytestmark = pytest.mark.asyncio

from app.core.visibility import visible_projects, visible_team_ids, visible_teams

# пользователь → (видимые проекты, видимые команды)
EXPECTED = {
    "admin": (set(), set()),
    "customer": (set(), set()),
    "organizer": ({"A", "B"}, {"A1", "A2", "B1"}),
    "curator_a": ({"A"}, {"A1", "A2"}),
    "curator_b": ({"B"}, {"B1"}),
    "teamlead_a1": ({"A"}, {"A1"}),
    "student_new": (set(), set()),
    "student_a1": ({"A"}, {"A1"}),
    "student_a2": ({"A"}, {"A2"}),   # проект виден, чужая команда A1 нет
    "student_b1": ({"B"}, {"B1"}),
}


@pytest.mark.parametrize("user_key", EXPECTED)
async def test_visible_projects_and_teams(db, world, user_key):
    user = world.users[user_key]
    projects = {p.name for p in (await db.execute(visible_projects(user))).scalars()}
    teams = {t.name for t in (await db.execute(visible_teams(user))).scalars()}
    assert (projects, teams) == EXPECTED[user_key]


@pytest.mark.parametrize("user_key", EXPECTED)
async def test_visible_team_ids_match_teams(db, world, user_key):
    user = world.users[user_key]
    ids = set((await db.execute(visible_team_ids(user))).scalars())
    teams = {t.id for t in (await db.execute(visible_teams(user))).scalars()}
    assert ids == teams


async def test_curator_sees_all_teams_of_own_project_only(db, world):
    teams = {t.name for t in (await db.execute(visible_teams(world.users["curator_a"]))).scalars()}
    assert "B1" not in teams and {"A1", "A2"} <= teams


async def test_membership_added_later_changes_visibility(db, world):
    from app.modules.teams.models import TeamMember
    u = world.users["student_b1"]
    db.add(TeamMember(user_id=u.id, team_id=world.team_a2.id, project_id=world.project_a.id, role="student"))
    await db.flush()
    projects = {p.name for p in (await db.execute(visible_projects(u))).scalars()}
    assert projects == {"A", "B"}
