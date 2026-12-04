import pytest
from sqlalchemy import select

from app.modules.tasks.models import Epic, Task, TaskStatus
from app.modules.teams.models import Team, TeamMember

pytestmark = pytest.mark.asyncio

API = "/api/v1"


async def _members(db, team_id):
    rows = await db.execute(
        select(TeamMember.user_id, TeamMember.role).where(TeamMember.team_id == team_id)
    )
    return {u: r for u, r in rows.all()}


async def _task(db, world, assignee_key, status=TaskStatus.IN_PROGRESS, name="Сделать отчёт"):
    epic = Epic(team_id=world.team_a1.id, name="Этап 1")
    db.add(epic)
    await db.flush()
    task = Task(team_id=world.team_a1.id, epic_id=epic.id, name=name,
                assignee_id=world.users[assignee_key].id, status=status)
    db.add(task)
    await db.flush()
    return task


async def test_organizer_creates_team(client_for, world):
    r = await (await client_for("organizer")).post(
        f"{API}/projects/{world.project_a.id}/teams", json={"name": "  Новая  ", "member_limit": 4})
    assert r.status_code == 201
    body = r.json()
    assert (body["name"], body["member_limit"], body["members_count"], body["free_seats"]) == ("Новая", 4, 0, 4)


@pytest.mark.parametrize("user_key,code", [
    ("curator_a", 403), ("teamlead_a1", 403), ("student_a1", 403),
    ("admin", 404), ("customer", 404), ("student_b1", 404),
])
async def test_create_team_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).post(
        f"{API}/projects/{world.project_a.id}/teams", json={"name": "X", "member_limit": 3})
    assert r.status_code == code


async def test_create_team_unknown_project_is_404(client_for):
    r = await (await client_for("organizer")).post(
        f"{API}/projects/999999/teams", json={"name": "X", "member_limit": 3})
    assert r.status_code == 404


@pytest.mark.parametrize("payload", [
    {"name": "", "member_limit": 3}, {"name": "   ", "member_limit": 3},
    {"name": "X", "member_limit": 0}, {"name": "X", "member_limit": 101}, {"name": "X"},
])
async def test_create_team_validation_is_422(client_for, world, payload):
    r = await (await client_for("organizer")).post(f"{API}/projects/{world.project_a.id}/teams", json=payload)
    assert r.status_code == 422


async def test_duplicate_name_in_project_is_409_but_ok_in_other_project(client_for, world):
    c = await client_for("organizer")
    dup = await c.post(f"{API}/projects/{world.project_a.id}/teams", json={"name": "a1", "member_limit": 3})
    assert dup.status_code == 409  # регистр не важен
    ok = await c.post(f"{API}/projects/{world.project_b.id}/teams", json={"name": "A1", "member_limit": 3})
    assert ok.status_code == 201


async def test_list_organizer_and_own_curator(client_for, world):
    for key in ("organizer", "curator_a"):
        r = await (await client_for(key)).get(f"{API}/projects/{world.project_a.id}/teams")
        assert r.status_code == 200
        assert [t["name"] for t in r.json()] == ["A1", "A2"]
    a1 = next(t for t in r.json() if t["name"] == "A1")
    assert (a1["members_count"], a1["free_seats"]) == (2, 3)


@pytest.mark.parametrize("user_key,code", [
    ("curator_b", 404), ("student_a1", 403), ("teamlead_a1", 403), ("admin", 404),
])
async def test_list_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).get(f"{API}/projects/{world.project_a.id}/teams")
    assert r.status_code == code


async def test_team_card_has_members_with_roles(client_for, world):
    r = await (await client_for("student_a1")).get(f"{API}/teams/{world.team_a1.id}")
    assert r.status_code == 200
    members = r.json()["members"]
    assert [m["role"] for m in members] == ["teamlead", "student"]
    assert {"user_id", "last_name", "first_name", "middle_name", "role"} == set(members[0])


@pytest.mark.parametrize("user_key,team,code", [
    ("student_a1", "team_a2", 404),   # чужая команда своего проекта
    ("student_b1", "team_a1", 404),
    ("curator_b", "team_a1", 404),
    ("curator_a", "team_a2", 200),
    ("organizer", "team_b1", 200),
    ("admin", "team_a1", 404),
])
async def test_team_card_visibility(client_for, world, user_key, team, code):
    r = await (await client_for(user_key)).get(f"{API}/teams/{getattr(world, team).id}")
    assert r.status_code == code


async def test_organizer_patches_name_and_limit(client_for, world):
    r = await (await client_for("organizer")).patch(
        f"{API}/teams/{world.team_a1.id}", json={"name": "Альфа", "member_limit": 2})
    assert r.status_code == 200
    assert (r.json()["name"], r.json()["member_limit"], r.json()["free_seats"]) == ("Альфа", 2, 0)


async def test_limit_cannot_go_below_members_count(client_for, world, db):
    r = await (await client_for("organizer")).patch(f"{API}/teams/{world.team_a1.id}", json={"member_limit": 1})
    assert r.status_code == 409
    team = await db.scalar(select(Team).where(Team.id == world.team_a1.id))
    assert team.member_limit == 5


async def test_patch_rename_to_existing_is_409_same_name_ok(client_for, world):
    c = await client_for("organizer")
    assert (await c.patch(f"{API}/teams/{world.team_a1.id}", json={"name": "A2"})).status_code == 409
    assert (await c.patch(f"{API}/teams/{world.team_a1.id}", json={"name": "A1"})).status_code == 200


async def test_patch_empty_body_is_422(client_for, world):
    r = await (await client_for("organizer")).patch(f"{API}/teams/{world.team_a1.id}", json={})
    assert r.status_code == 422


@pytest.mark.parametrize("user_key,code", [
    ("curator_a", 403), ("teamlead_a1", 403), ("student_a1", 403), ("curator_b", 404), ("admin", 404),
])
async def test_patch_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).patch(f"{API}/teams/{world.team_a1.id}", json={"name": "Z"})
    assert r.status_code == code


async def test_add_member_gets_student_role(client_for, world, db):
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_new"].id})
    assert r.status_code == 201
    assert r.json()["role"] == "student"
    assert (await _members(db, world.team_a1.id))[world.users["student_new"].id] == "student"


async def test_curator_can_add_member(client_for, world):
    r = await (await client_for("curator_a")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_new"].id})
    assert r.status_code == 201


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 403), ("student_a1", 403), ("curator_b", 404), ("admin", 404), ("customer", 404),
])
async def test_add_member_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_new"].id})
    assert r.status_code == code


async def test_add_user_already_in_project_is_409(client_for, world):
    # student_a2 уже в A2 того же проекта A
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_a2"].id})
    assert r.status_code == 409
    assert "already a member of a team in this project" in r.json()["detail"]


async def test_add_same_team_twice_is_409(client_for, world):
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_a1"].id})
    assert r.status_code == 409


async def test_add_user_from_other_project_is_allowed(client_for, world):
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_b1"].id})
    assert r.status_code == 201


async def test_add_over_limit_is_409(client_for, world):
    c = await client_for("organizer")
    assert (await c.patch(f"{API}/teams/{world.team_a1.id}", json={"member_limit": 2})).status_code == 200
    r = await c.post(f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users["student_new"].id})
    assert r.status_code == 409
    assert r.json()["detail"] == "no free seats in the team"


@pytest.mark.parametrize("user_key", ["organizer", "curator_b", "admin", "customer"])
async def test_only_students_can_be_added(client_for, world, user_key):
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": world.users[user_key].id})
    assert r.status_code == 409


async def test_add_unknown_user_is_404(client_for, world):
    r = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/members", json={"user_id": 999999})
    assert r.status_code == 404


async def test_remove_member(client_for, world, db):
    r = await (await client_for("curator_a")).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}")
    assert r.status_code == 204
    assert world.users["student_a1"].id not in await _members(db, world.team_a1.id)


async def test_remove_non_member_is_404(client_for, world):
    r = await (await client_for("organizer")).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a2'].id}")
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [("teamlead_a1", 403), ("student_a1", 403), ("curator_b", 404)])
async def test_remove_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}")
    assert r.status_code == code


@pytest.mark.parametrize("status", [TaskStatus.NEW, TaskStatus.PLANNED,
                                    TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW])
async def test_remove_member_with_unfinished_task_is_409(client_for, world, db, status):
    task = await _task(db, world, "student_a1", status)
    r = await (await client_for("organizer")).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}")
    assert r.status_code == 409
    assert r.json()["detail"]["tasks"] == [{"id": task.id, "name": "Сделать отчёт"}]
    assert world.users["student_a1"].id in await _members(db, world.team_a1.id)


async def test_remove_member_with_only_done_tasks_is_ok(client_for, world, db):
    await _task(db, world, "student_a1", TaskStatus.DONE)
    r = await (await client_for("organizer")).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}")
    assert r.status_code == 204


async def test_other_members_tasks_do_not_block_removal(client_for, world, db):
    await _task(db, world, "teamlead_a1")  # задача у тимлида, удаляем студента
    r = await (await client_for("organizer")).delete(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}")
    assert r.status_code == 204


async def test_curator_assigns_teamlead_and_back(client_for, world, db):
    c = await client_for("curator_a")
    url = f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}/role"
    r = await c.patch(url, json={"role": "teamlead"})
    assert (r.status_code, r.json()["role"]) == (200, "teamlead")
    assert (await _members(db, world.team_a1.id))[world.users["student_a1"].id] == "teamlead"
    assert (await c.patch(url, json={"role": "student"})).json()["role"] == "student"


@pytest.mark.parametrize("role", ["curator", "organizer", "admin", "", "TEAMLEAD"])
async def test_role_only_teamlead_or_student(client_for, world, role):
    r = await (await client_for("organizer")).patch(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}/role", json={"role": role})
    assert r.status_code == 422


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 200), ("curator_a", 200), ("teamlead_a1", 403), ("student_a1", 403),
    ("curator_b", 404), ("admin", 404),
])
async def test_role_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).patch(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a1'].id}/role",
        json={"role": "teamlead"})
    assert r.status_code == code


async def test_role_of_non_member_is_404(client_for, world):
    r = await (await client_for("organizer")).patch(
        f"{API}/teams/{world.team_a1.id}/members/{world.users['student_a2'].id}/role",
        json={"role": "teamlead"})
    assert r.status_code == 404
