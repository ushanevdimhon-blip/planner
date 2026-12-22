from datetime import date, datetime

import pytest
from sqlalchemy import select

from app.modules.kanban import service as kanban_service
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.tasks.models import Epic, Task, TaskStatus

pytestmark = pytest.mark.asyncio

API = "/api/v1"


async def make_sprint(db, team, status=SprintStatus.ACTIVE, name="Спринт 1"):
    s = Sprint(team_id=team.id, name=name, start_date=date(2026, 12, 14),
               end_date=date(2026, 12, 21), status=status)
    db.add(s)
    await db.flush()
    return s


async def make_epic(db, team):
    e = Epic(team_id=team.id, name="Эпик")
    db.add(e)
    await db.flush()
    return e


async def make_task(db, team, epic, assignee=None, sprint=None, status=TaskStatus.PLANNED,
                    name="Задача", **kw):
    t = Task(team_id=team.id, epic_id=epic.id, sprint_id=sprint.id if sprint else None,
             assignee_id=assignee.id if assignee else None, name=name, status=status, **kw)
    db.add(t)
    await db.flush()
    return t


@pytest.fixture
def events(monkeypatch):
    """Перехватываем события для WebSocket: проверяем, что и когда отправляется."""
    sent = []
    monkeypatch.setattr(kanban_service, "emit_after_commit",
                        lambda db, room, type_, data: sent.append((room, type_, data)))
    return sent


# ======================= №68: доска =======================

async def test_board_without_active_sprint_has_four_empty_columns(client_for, world):
    r = await (await client_for("teamlead_a1")).get(f"{API}/teams/{world.team_a1.id}/kanban")
    assert r.status_code == 200
    body = r.json()
    assert body["sprint"] is None
    assert [c["status"] for c in body["columns"]] == ["planned", "in_progress", "in_review", "done"]
    assert all(c["tasks"] == [] for c in body["columns"])


async def test_board_groups_active_sprint_tasks_by_column(client_for, world, db):
    team, student = world.team_a1, world.users["student_a1"]
    sprint, epic = await make_sprint(db, team), await make_epic(db, team)
    closed = await make_sprint(db, team, SprintStatus.CLOSED, name="Старый")
    t1 = await make_task(db, team, epic, student, sprint, TaskStatus.PLANNED, "Первая",
                         deadline=datetime(2026, 12, 20), tags="бэк")
    t2 = await make_task(db, team, epic, None, sprint, TaskStatus.IN_PROGRESS, "Вторая")
    t3 = await make_task(db, team, epic, student, sprint, TaskStatus.DONE, "Третья")
    await make_task(db, team, epic, student, None, TaskStatus.NEW, "В бэклоге")
    await make_task(db, team, epic, student, closed, TaskStatus.DONE, "Из старого спринта")

    r = await (await client_for("student_a1")).get(f"{API}/teams/{team.id}/kanban")
    body = r.json()
    assert body["sprint"]["id"] == sprint.id and body["sprint"]["name"] == "Спринт 1"
    cols = {c["status"]: c["tasks"] for c in body["columns"]}
    assert [t["id"] for t in cols["planned"]] == [t1.id]
    assert [t["id"] for t in cols["in_progress"]] == [t2.id]
    assert cols["in_review"] == []
    assert [t["id"] for t in cols["done"]] == [t3.id]

    card = cols["planned"][0]
    assert card["deadline"] == "2026-12-20" and card["tags"] == "бэк"
    assert card["assignee"]["id"] == student.id and card["assignee"]["last_name"] == student.last_name
    assert cols["in_progress"][0]["assignee"] is None


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200), ("student_a1", 200), ("curator_a", 200), ("organizer", 200),
    ("student_b1", 404), ("curator_b", 404), ("customer", 404), ("admin", 404),
])
async def test_board_access_by_role(client_for, world, user_key, code):
    r = await (await client_for(user_key)).get(f"{API}/teams/{world.team_a1.id}/kanban")
    assert r.status_code == code


async def test_board_requires_token(client, world):
    assert (await client.get(f"{API}/teams/{world.team_a1.id}/kanban")).status_code == 401


# ======================= №69: перемещение =======================

async def setup_card(db, world, assignee_key="student_a1", status=TaskStatus.PLANNED):
    team = world.team_a1
    sprint, epic = await make_sprint(db, team), await make_epic(db, team)
    task = await make_task(db, team, epic, world.users[assignee_key], sprint, status)
    return task, sprint


async def move(client_for, user_key, task, status):
    return await (await client_for(user_key)).patch(
        f"{API}/kanban/tasks/{task.id}/move", json={"status": status})


async def test_teamlead_moves_any_card_and_event_is_emitted(client_for, world, db, events):
    task, sprint = await setup_card(db, world)
    r = await move(client_for, "teamlead_a1", task, "in_review")
    assert r.status_code == 200
    assert r.json()["status"] == "in_review" and r.json()["id"] == task.id
    await db.refresh(task)
    assert task.status == TaskStatus.IN_REVIEW

    assert len(events) == 1
    room, type_, data = events[0]
    assert room == f"team:{world.team_a1.id}" and type_ == "task.moved"
    assert data["from"] == "planned" and data["to"] == "in_review"
    assert data["actor_id"] == world.users["teamlead_a1"].id and data["sprint_id"] == sprint.id
    assert data["task"]["id"] == task.id and data["task"]["status"] == "in_review"


async def test_assignee_moves_own_card_to_any_column_and_back(client_for, world, db, events):
    task, _ = await setup_card(db, world)
    for status in ("done", "in_progress", "planned"):
        assert (await move(client_for, "student_a1", task, status)).status_code == 200
    await db.refresh(task)
    assert task.status == TaskStatus.PLANNED
    assert len(events) == 3


async def test_student_cannot_move_someone_elses_card(client_for, world, db, events):
    task, _ = await setup_card(db, world, assignee_key="teamlead_a1")
    r = await move(client_for, "student_a1", task, "done")
    assert r.status_code == 403
    await db.refresh(task)
    assert task.status == TaskStatus.PLANNED and events == []


@pytest.mark.parametrize("user_key", ["curator_a", "organizer"])
async def test_curator_and_organizer_only_view_the_board(client_for, world, db, user_key):
    task, _ = await setup_card(db, world)
    assert (await move(client_for, user_key, task, "done")).status_code == 403


async def test_move_to_same_column_is_noop(client_for, world, db, events):
    task, _ = await setup_card(db, world)
    r = await move(client_for, "teamlead_a1", task, "planned")
    assert r.status_code == 200 and r.json()["status"] == "planned"
    assert events == []


async def test_cannot_move_task_outside_active_sprint(client_for, world, db, events):
    team = world.team_a1
    epic = await make_epic(db, team)
    backlog = await make_task(db, team, epic, world.users["student_a1"], None, TaskStatus.NEW)
    closed = await make_sprint(db, team, SprintStatus.CLOSED)
    in_closed = await make_task(db, team, epic, world.users["student_a1"], closed, TaskStatus.DONE)

    assert (await move(client_for, "teamlead_a1", backlog, "planned")).status_code == 409
    assert (await move(client_for, "teamlead_a1", in_closed, "in_progress")).status_code == 409
    assert events == []


async def test_foreign_and_missing_tasks_are_404(client_for, world, db):
    team_b = world.team_b1
    sprint, epic = await make_sprint(db, team_b), await make_epic(db, team_b)
    foreign = await make_task(db, team_b, epic, world.users["student_b1"], sprint)

    assert (await move(client_for, "teamlead_a1", foreign, "done")).status_code == 404
    missing = Task(id=999999)
    assert (await move(client_for, "teamlead_a1", missing, "done")).status_code == 404


@pytest.mark.parametrize("status", ["new", "bogus", "", None])
async def test_move_validates_status(client_for, world, db, status):
    task, _ = await setup_card(db, world)
    r = await (await client_for("teamlead_a1")).patch(
        f"{API}/kanban/tasks/{task.id}/move", json={"status": status})
    assert r.status_code == 422


async def test_move_requires_token(client, world, db):
    task, _ = await setup_card(db, world)
    r = await client.patch(f"{API}/kanban/tasks/{task.id}/move", json={"status": "done"})
    assert r.status_code == 401
