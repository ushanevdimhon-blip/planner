from dataclasses import dataclass

import pytest
from sqlalchemy import func, select

from app.core import events
from app.modules.notifications.models import Notification

pytestmark = pytest.mark.asyncio


@dataclass(frozen=True)
class _Ping:
    user_id: int


async def test_handlers_run_in_order_and_failure_is_isolated(db, world):
    calls = []
    uid = world.users["student_a1"].id

    @events.subscribe(_Ping)
    async def writes_then_fails(session, e):
        session.add(Notification(user_id=e.user_id, text="не должно сохраниться"))
        await session.flush()
        raise RuntimeError("boom")

    @events.subscribe(_Ping)
    async def ok(session, e):
        calls.append(e.user_id)
        session.add(Notification(user_id=e.user_id, text="сохранится"))

    await events.publish(db, _Ping(uid))  # исключение не вылетает

    texts = (await db.scalars(select(Notification.text).where(Notification.user_id == uid))).all()
    assert calls == [uid]
    assert texts == ["сохранится"]  # запись упавшего обработчика откатилась вместе со SAVEPOINT


async def test_publish_without_subscribers_is_noop(db):
    @dataclass(frozen=True)
    class _Nobody:
        pass
    await events.publish(db, _Nobody())


async def test_subscribe_twice_does_not_duplicate():
    @dataclass(frozen=True)
    class _Once:
        pass

    async def h(session, e):
        pass

    events.subscribe(_Once)(h)
    events.subscribe(_Once)(h)
    assert events._handlers[_Once] == [h]
