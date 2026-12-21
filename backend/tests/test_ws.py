import asyncio

import pytest

from app.core.security import create_jwt_token
from app.core.ws import ConnectionManager, emit_after_commit, flush_pending, manager
from app.realtime.router import MAX_ROOMS, authenticate, can_join, handle_message

pytestmark = pytest.mark.asyncio


class FakeWS:
    def __init__(self, dead=False):
        self.sent, self.dead = [], dead

    async def send_json(self, message):
        if self.dead:
            raise RuntimeError("closed")
        self.sent.append(message)


# ======================= менеджер =======================

async def test_send_to_room_reaches_only_members():
    m, a, b = ConnectionManager(), FakeWS(), FakeWS()
    m.join(a, "team:1")
    m.join(b, "team:2")
    await m.send_to_room("team:1", {"x": 1})
    assert a.sent == [{"x": 1}] and b.sent == []


async def test_dead_connection_is_dropped_and_others_still_get_message():
    m, dead, alive = ConnectionManager(), FakeWS(dead=True), FakeWS()
    m.join(dead, "team:1")
    m.join(alive, "team:1")
    await m.send_to_room("team:1", {"x": 1})
    assert alive.sent == [{"x": 1}]
    assert m.rooms_of(dead) == set()


async def test_disconnect_removes_from_all_rooms():
    m, ws = ConnectionManager(), FakeWS()
    m.join(ws, "user:1")
    m.join(ws, "team:1")
    m.disconnect(ws)
    await m.send_to_room("team:1", {"x": 1})
    assert ws.sent == [] and m.rooms_of(ws) == set()


# ======================= аутентификация =======================

async def test_authenticate(db, world):
    user = world.users["student_a1"]
    assert await authenticate(db, create_jwt_token(user.id)) == user.id
    assert await authenticate(db, None) is None
    assert await authenticate(db, "garbage") is None
    assert await authenticate(db, create_jwt_token(999999)) is None  # пользователя нет


# ======================= доступ к комнатам =======================

async def test_can_join_rules(db, world):
    lead, stud_b, admin = world.users["teamlead_a1"], world.users["student_b1"], world.users["admin"]
    t = world.team_a1.id
    assert await can_join(db, lead.id, f"user:{lead.id}")
    assert not await can_join(db, lead.id, f"user:{stud_b.id}")       # чужая личная комната
    assert await can_join(db, lead.id, f"team:{t}")
    assert await can_join(db, world.users["organizer"].id, f"team:{t}")
    assert await can_join(db, world.users["curator_a"].id, f"team:{t}")
    assert not await can_join(db, stud_b.id, f"team:{t}")            # чужая команда
    assert not await can_join(db, world.users["curator_b"].id, f"team:{t}")
    assert not await can_join(db, admin.id, f"team:{t}")
    assert not await can_join(db, lead.id, "team:999999")
    for bad in ("team:", "team:abc", "room:1", "", "team:1:2"):
        assert not await can_join(db, lead.id, bad)


# ======================= сообщения клиента =======================

async def test_subscribe_unsubscribe_ping(db, world):
    lead, ws = world.users["teamlead_a1"], FakeWS()
    room = f"team:{world.team_a1.id}"
    try:
        assert await handle_message(db, lead.id, ws, {"action": "ping"}) == {"type": "pong"}
        assert (await handle_message(db, lead.id, ws, {"action": "subscribe", "room": room}))["type"] == "subscribed"
        await manager.send_to_room(room, {"type": "t", "data": {}})
        assert ws.sent == [{"type": "t", "data": {}}]
        await handle_message(db, lead.id, ws, {"action": "unsubscribe", "room": room})
        await manager.send_to_room(room, {"type": "t2", "data": {}})
        assert len(ws.sent) == 1
    finally:
        manager.disconnect(ws)


async def test_subscribe_forbidden_and_bad_messages(db, world):
    stud_b, ws = world.users["student_b1"], FakeWS()
    try:
        r = await handle_message(db, stud_b.id, ws, {"action": "subscribe", "room": f"team:{world.team_a1.id}"})
        assert r["type"] == "error" and r["detail"] == "forbidden"
        assert (await handle_message(db, stud_b.id, ws, {"action": "dance"}))["type"] == "error"
        assert (await handle_message(db, stud_b.id, ws, ["x"]))["type"] == "error"
        assert (await handle_message(db, stud_b.id, ws, {"action": "subscribe"}))["detail"] == "forbidden"
        assert manager.rooms_of(ws) == set()
    finally:
        manager.disconnect(ws)


async def test_cannot_leave_own_user_room(db, world):
    user, ws = world.users["student_a1"], FakeWS()
    manager.join(ws, f"user:{user.id}")
    try:
        await handle_message(db, user.id, ws, {"action": "unsubscribe", "room": f"user:{user.id}"})
        assert f"user:{user.id}" in manager.rooms_of(ws)
    finally:
        manager.disconnect(ws)


async def test_room_limit(db, world):
    lead, ws = world.users["teamlead_a1"], FakeWS()
    for i in range(MAX_ROOMS):
        manager.join(ws, f"junk:{i}")
    try:
        r = await handle_message(db, lead.id, ws, {"action": "subscribe", "room": f"user:{lead.id}"})
        assert r["detail"] == "too many rooms"
    finally:
        manager.disconnect(ws)


# ======================= отправка после коммита =======================

async def test_emit_after_commit_is_sent_only_on_flush(db):
    ws = FakeWS()
    manager.join(ws, "user:42")
    try:
        emit_after_commit(db, "user:42", "notification", {"text": "привет"})
        await asyncio.sleep(0)
        assert ws.sent == []                      # до коммита ничего не уходит

        flush_pending(db.sync_session)            # то, что делает after_commit
        await asyncio.sleep(0)
        assert ws.sent == [{"type": "notification", "data": {"text": "привет"}}]

        flush_pending(db.sync_session)            # очередь пуста: повтора нет
        await asyncio.sleep(0)
        assert len(ws.sent) == 1
    finally:
        manager.disconnect(ws)
