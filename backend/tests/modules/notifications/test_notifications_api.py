from datetime import datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.notifications import service
from app.modules.notifications.models import Notification, NotificationStatus

pytestmark = pytest.mark.asyncio

API = "/api/v1"
BASE = datetime(2026, 12, 1, 10, 0)


async def make(db, user, text="Тест", status=NotificationStatus.NEW, minutes=0):
    n = Notification(user_id=user.id, text=text, status=status, created_at=BASE + timedelta(minutes=minutes))
    db.add(n)
    await db.flush()
    return n


async def status_of(db, n):
    await db.refresh(n)
    return n.status


# ======================= №89: список =======================

async def test_list_returns_only_own_newest_first(client_for, world, db):
    me, other = world.users["student_a1"], world.users["student_a2"]
    old = await make(db, me, "старое", minutes=0)
    new = await make(db, me, "новое", minutes=10)
    await make(db, other, "чужое", minutes=5)

    r = await (await client_for("student_a1")).get(f"{API}/notifications")
    assert r.status_code == 200
    body = r.json()
    assert [i["id"] for i in body["items"]] == [new.id, old.id]
    assert body["total"] == 2
    assert set(body["items"][0]) == {"id", "text", "status", "created_at"}
    assert body["items"][0]["status"] == "new"


async def test_list_pagination(client_for, world, db):
    me = world.users["student_a1"]
    ns = [await make(db, me, f"n{i}", minutes=i) for i in range(5)]
    expected = [n.id for n in reversed(ns)]  # от новых к старым

    c = await client_for("student_a1")
    page1 = (await c.get(f"{API}/notifications", params={"limit": 2, "offset": 0})).json()
    page2 = (await c.get(f"{API}/notifications", params={"limit": 2, "offset": 2})).json()
    page3 = (await c.get(f"{API}/notifications", params={"limit": 2, "offset": 4})).json()
    assert [i["id"] for i in page1["items"]] == expected[:2]
    assert [i["id"] for i in page2["items"]] == expected[2:4]
    assert [i["id"] for i in page3["items"]] == expected[4:]
    assert page1["total"] == 5


async def test_list_status_filter(client_for, world, db):
    me = world.users["student_a1"]
    unread = await make(db, me, "н", minutes=1)
    await make(db, me, "п", status=NotificationStatus.READ, minutes=2)

    r = await (await client_for("student_a1")).get(f"{API}/notifications", params={"status": "new"})
    assert [i["id"] for i in r.json()["items"]] == [unread.id]
    assert r.json()["total"] == 1


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"status": "bogus"}])
async def test_list_validates_params(client_for, params):
    r = await (await client_for("student_a1")).get(f"{API}/notifications", params=params)
    assert r.status_code == 422


async def test_list_empty(client_for):
    r = await (await client_for("organizer")).get(f"{API}/notifications")
    assert r.status_code == 200
    assert r.json()["items"] == [] and r.json()["total"] == 0


async def test_endpoints_require_token(client):
    assert (await client.get(f"{API}/notifications")).status_code == 401
    assert (await client.get(f"{API}/notifications/unread-count")).status_code == 401
    assert (await client.post(f"{API}/notifications/read", json={"all": True})).status_code == 401


# ======================= №89: счётчик =======================

async def test_unread_count_counts_only_own_new(client_for, world, db):
    me, other = world.users["student_a1"], world.users["student_a2"]
    await make(db, me)
    await make(db, me)
    await make(db, me, status=NotificationStatus.READ)
    await make(db, other)

    r = await (await client_for("student_a1")).get(f"{API}/notifications/unread-count")
    assert r.status_code == 200
    assert r.json() == {"count": 2}


async def test_unread_count_zero(client_for):
    r = await (await client_for("curator_a")).get(f"{API}/notifications/unread-count")
    assert r.json() == {"count": 0}


# ======================= №90: отметка прочитанными =======================

async def test_mark_one_read_decreases_counter(client_for, world, db):
    me = world.users["student_a1"]
    a, b = await make(db, me), await make(db, me)
    c = await client_for("student_a1")

    r = await c.post(f"{API}/notifications/read", json={"ids": [a.id]})
    assert r.status_code == 200
    assert r.json() == {"marked": 1, "unread": 1}
    assert await status_of(db, a) == NotificationStatus.READ
    assert await status_of(db, b) == NotificationStatus.NEW
    assert (await c.get(f"{API}/notifications/unread-count")).json() == {"count": 1}


async def test_mark_several_read(client_for, world, db):
    me = world.users["student_a1"]
    ns = [await make(db, me) for _ in range(3)]
    r = await (await client_for("student_a1")).post(
        f"{API}/notifications/read", json={"ids": [ns[0].id, ns[1].id]})
    assert r.json() == {"marked": 2, "unread": 1}


async def test_mark_all_read_touches_only_own(client_for, world, db):
    me, other = world.users["student_a1"], world.users["student_a2"]
    mine = [await make(db, me), await make(db, me)]
    foreign = await make(db, other)

    r = await (await client_for("student_a1")).post(f"{API}/notifications/read", json={"all": True})
    assert r.status_code == 200
    assert r.json() == {"marked": 2, "unread": 0}
    for n in mine:
        assert await status_of(db, n) == NotificationStatus.READ
    assert await status_of(db, foreign) == NotificationStatus.NEW


async def test_mark_read_is_idempotent(client_for, world, db):
    me = world.users["student_a1"]
    n = await make(db, me, status=NotificationStatus.READ)
    c = await client_for("student_a1")
    r = await c.post(f"{API}/notifications/read", json={"ids": [n.id]})
    assert r.status_code == 200
    assert r.json() == {"marked": 0, "unread": 0}


async def test_mark_foreign_notification_is_404_and_changes_nothing(client_for, world, db):
    me, other = world.users["student_a1"], world.users["student_a2"]
    mine, foreign = await make(db, me), await make(db, other)

    r = await (await client_for("student_a1")).post(
        f"{API}/notifications/read", json={"ids": [mine.id, foreign.id]})
    assert r.status_code == 404
    assert await status_of(db, mine) == NotificationStatus.NEW      # запрос атомарный
    assert await status_of(db, foreign) == NotificationStatus.NEW


async def test_mark_nonexistent_is_404(client_for):
    r = await (await client_for("student_a1")).post(f"{API}/notifications/read", json={"ids": [999999]})
    assert r.status_code == 404


@pytest.mark.parametrize("body", [
    {}, {"ids": []}, {"all": False}, {"ids": [1], "all": True}, {"ids": ["x"]}, {"ids": list(range(1, 102))},
])
async def test_mark_read_validates_body(client_for, body):
    r = await (await client_for("student_a1")).post(f"{API}/notifications/read", json=body)
    assert r.status_code == 422


# ======================= сервисный помощник для подписчиков =======================

async def test_create_notification_helper(db, world):
    user = world.users["student_a1"]
    n = await service.create_notification(db, user.id, "Вас назначили ответственным")
    saved = await db.scalar(select(Notification).where(Notification.id == n.id))
    assert saved.user_id == user.id
    assert saved.text == "Вас назначили ответственным"
    assert saved.status == NotificationStatus.NEW
    assert saved.created_at is not None
