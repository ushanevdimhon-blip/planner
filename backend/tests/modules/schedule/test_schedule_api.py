from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.modules.schedule.models import Schedule

pytestmark = pytest.mark.asyncio

API = "/api/v1"

# 2026-12-07 это понедельник, 2026-12-13 воскресенье, 2026-12-14 снова понедельник
MON = "2026-12-07"


def slot(start: str, free: bool = True) -> dict:
    return {"start": start, "free": free}


async def put(client, *slots):
    return await client.put(f"{API}/schedule/slots", json={"slots": list(slots)})


async def starts_of(db, world, user_key):
    rows = await db.scalars(
        select(Schedule.start_time).where(Schedule.user_id == world.users[user_key].id)
        .order_by(Schedule.start_time)
    )
    return list(rows)


async def matrix(client, week=MON):
    r = await client.get(f"{API}/schedule", params={"week": week} if week else None)
    assert r.status_code == 200, r.text
    return r.json()


def by_user(body, world, user_key):
    uid = world.users[user_key].id
    return next((p for p in body["participants"] if p["user_id"] == uid), None)


# ======================= №84: отметка слотов =======================

async def test_mark_creates_one_hour_slots(client_for, world, db):
    r = await put(await client_for("student_a1"), slot("2026-12-08T10:00:00"), slot("2026-12-08T11:00:00"))
    assert r.status_code == 200
    assert r.json() == {"marked": 2, "unmarked": 0}
    rows = (await db.execute(
        select(Schedule.start_time, Schedule.end_time).where(Schedule.user_id == world.users["student_a1"].id)
        .order_by(Schedule.start_time))).all()
    assert [(s, e - s) for s, e in rows] == [
        (datetime(2026, 12, 8, 10), timedelta(hours=1)),
        (datetime(2026, 12, 8, 11), timedelta(hours=1)),
    ]


async def test_repeated_mark_does_not_duplicate(client_for, world, db):
    c = await client_for("student_a1")
    await put(c, slot("2026-12-08T10:00:00"))
    r = await put(c, slot("2026-12-08T10:00:00"))
    assert r.json() == {"marked": 0, "unmarked": 0}
    count = await db.scalar(select(func.count()).select_from(Schedule)
                            .where(Schedule.user_id == world.users["student_a1"].id))
    assert count == 1


async def test_unmark_removes_slot_and_is_idempotent(client_for, world, db):
    c = await client_for("student_a1")
    await put(c, slot("2026-12-08T10:00:00"))
    assert (await put(c, slot("2026-12-08T10:00:00", False))).json() == {"marked": 0, "unmarked": 1}
    assert await starts_of(db, world, "student_a1") == []
    assert (await put(c, slot("2026-12-08T10:00:00", False))).json() == {"marked": 0, "unmarked": 0}


async def test_mixed_request(client_for, world, db):
    c = await client_for("student_a1")
    await put(c, slot("2026-12-08T10:00:00"))
    r = await put(c, slot("2026-12-08T10:00:00", False), slot("2026-12-08T12:00:00"))
    assert r.json() == {"marked": 1, "unmarked": 1}
    assert await starts_of(db, world, "student_a1") == [datetime(2026, 12, 8, 12)]


async def test_last_value_wins_for_same_hour_in_one_request(client_for, world, db):
    r = await put(await client_for("student_a1"),
                  slot("2026-12-08T10:00:00", True), slot("2026-12-08T10:00:00", False))
    assert r.json() == {"marked": 0, "unmarked": 0}
    assert await starts_of(db, world, "student_a1") == []


async def test_user_cannot_touch_foreign_slots(client_for, world, db):
    """В запросе нет user_id: «снять» тот же час у другого пользователя ничего не меняет у первого."""
    await put(await client_for("student_a1"), slot("2026-12-08T10:00:00"))
    r = await put(await client_for("student_a2"), slot("2026-12-08T10:00:00", False))
    assert r.json() == {"marked": 0, "unmarked": 0}
    assert await starts_of(db, world, "student_a1") == [datetime(2026, 12, 8, 10)]
    assert await starts_of(db, world, "student_a2") == []


async def test_same_hour_for_different_users_is_allowed(client_for, world, db):
    await put(await client_for("student_a1"), slot("2026-12-08T10:00:00"))
    r = await put(await client_for("student_a2"), slot("2026-12-08T10:00:00"))
    assert r.json()["marked"] == 1


@pytest.mark.parametrize("start", [
    "2026-12-08T10:30:00", "2026-12-08T10:00:30", "2026-12-08T10:00:00.5",
    "2026-12-08T10:00:00Z", "2026-12-08T10:00:00+05:00", "not-a-date", "",
])
async def test_start_must_be_whole_naive_hour(client_for, start):
    r = await put(await client_for("student_a1"), slot(start))
    assert r.status_code == 422


@pytest.mark.parametrize("body", [
    {}, {"slots": []}, {"slots": [{"start": "2026-12-08T10:00:00"}]},
    {"slots": [{"free": True}]}, {"slots": [{"start": "2026-12-08T10:00:00", "free": "maybe"}]},
])
async def test_put_body_validation_is_422(client_for, body):
    r = await (await client_for("student_a1")).put(f"{API}/schedule/slots", json=body)
    assert r.status_code == 422


async def test_too_many_slots_is_422(client_for):
    base = datetime(2026, 1, 1)
    slots = [slot((base + timedelta(hours=i)).isoformat()) for i in range(201)]
    assert (await put(await client_for("student_a1"), *slots)).status_code == 422


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 200), ("curator_a", 200), ("customer", 200),
    ("teamlead_a1", 200), ("student_a1", 200), ("admin", 403),
])
async def test_mark_permissions(client_for, user_key, code):
    r = await put(await client_for(user_key), slot("2026-12-08T10:00:00"))
    assert r.status_code == code


async def test_mark_without_token_is_401(client):
    r = await client.put(f"{API}/schedule/slots", json={"slots": [slot("2026-12-08T10:00:00")]})
    assert r.status_code == 401


# ======================= №85: матрица доступности =======================

async def test_week_is_monday_based_for_any_day(client_for):
    c = await client_for("student_a1")
    for day in ("2026-12-07", "2026-12-09", "2026-12-13"):
        body = await matrix(c, day)
        assert body["week_start"] == "2026-12-07"
        assert body["days"][0] == "2026-12-07" and body["days"][-1] == "2026-12-13"
        assert len(body["days"]) == 7


async def test_default_week_is_current(client_for):
    body = await matrix(await client_for("student_a1"), week=None)
    assert datetime.fromisoformat(body["week_start"]).weekday() == 0


@pytest.mark.parametrize("week", ["bad", "2026-13-01", "07.12.2026"])
async def test_invalid_week_is_422(client_for, week):
    r = await (await client_for("student_a1")).get(f"{API}/schedule", params={"week": week})
    assert r.status_code == 422


async def test_participants_are_all_projects_without_outsiders(client_for, world):
    body = await matrix(await client_for("student_a1"))
    ids = {p["user_id"] for p in body["participants"]}
    expected = {world.users[k].id for k in (
        "organizer", "curator_a", "curator_b", "customer",
        "teamlead_a1", "student_a1", "student_a2", "student_b1")}
    assert ids == expected  # админ и студент без команды в матрице не показываются
    for k in ("admin", "student_new"):
        assert world.users[k].id not in ids


async def test_organizers_curators_and_customers_are_pinned_first(client_for, world):
    body = await matrix(await client_for("student_a1"))
    ps = body["participants"]
    assert [p["pinned"] for p in ps] == [True] * 4 + [False] * (len(ps) - 4)
    assert ps[0]["user_id"] == world.users["organizer"].id                       # Организаторы
    assert {ps[1]["user_id"], ps[2]["user_id"]} == {
        world.users["curator_a"].id, world.users["curator_b"].id}               # затем Кураторы
    assert ps[3]["user_id"] == world.users["customer"].id                        # затем Заказчики


async def test_only_name_projects_and_slots_are_exposed(client_for, world):
    body = await matrix(await client_for("student_b1"))
    assert set(body) == {"week_start", "days", "participants"}
    for p in body["participants"]:
        assert set(p) == {"user_id", "last_name", "first_name", "middle_name", "projects", "pinned", "slots"}
    text = str(body).lower()
    assert "example.com" not in text and "hash" not in text and "login" not in text


async def test_project_names(client_for, world):
    body = await matrix(await client_for("student_a1"))
    assert by_user(body, world, "student_a1")["projects"] == ["A"]
    assert by_user(body, world, "student_b1")["projects"] == ["B"]
    assert by_user(body, world, "curator_a")["projects"] == ["A"]
    assert by_user(body, world, "customer")["projects"] == []
    org = by_user(body, world, "organizer")
    assert (org["projects"], org["pinned"]) == ([], True)    # Организатор закреплён, без проектов


async def test_slots_are_shown_for_the_requested_week_only(client_for, world):
    c = await client_for("student_a1")
    await put(c, slot("2026-12-07T09:00:00"), slot("2026-12-13T23:00:00"),   # первый и последний час недели
              slot("2026-12-14T00:00:00"), slot("2026-12-06T23:00:00"))      # соседние недели
    me = by_user(await matrix(c, MON), world, "student_a1")
    assert me["slots"] == ["2026-12-07T09:00:00", "2026-12-13T23:00:00"]
    nxt = by_user(await matrix(c, "2026-12-14"), world, "student_a1")
    assert nxt["slots"] == ["2026-12-14T00:00:00"]


async def test_others_see_my_slots_and_rows_without_slots_stay(client_for, world):
    await put(await client_for("curator_a"), slot("2026-12-09T15:00:00"))
    body = await matrix(await client_for("customer"))
    assert by_user(body, world, "curator_a")["slots"] == ["2026-12-09T15:00:00"]
    assert by_user(body, world, "student_a2")["slots"] == []


@pytest.mark.parametrize("user_key", ["organizer", "curator_a", "customer", "teamlead_a1", "student_a1"])
async def test_view_allowed_for_everyone_except_admin(client_for, user_key):
    r = await (await client_for(user_key)).get(f"{API}/schedule")
    assert r.status_code == 200


async def test_admin_cannot_view_schedule(client_for):
    assert (await (await client_for("admin")).get(f"{API}/schedule")).status_code == 403


async def test_view_without_token_is_401(client):
    assert (await client.get(f"{API}/schedule")).status_code == 401
