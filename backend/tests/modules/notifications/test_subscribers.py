import pytest
from sqlalchemy import select

from app.modules.notifications.models import Notification

pytestmark = pytest.mark.asyncio

API = "/api/v1"


async def texts_of(db, user):
    return (await db.scalars(
        select(Notification.text).where(Notification.user_id == user.id))).all()


async def create_protocol(client, team, ids, topic="Планёрка"):
    return await client.post(f"{API}/teams/{team.id}/protocols", json={
        "topic": topic, "meeting_date": "2026-12-18T10:35:52.578Z", "participant_ids": ids})


async def test_failed_protocol_creation_sends_no_notifications(client_for, world, db):
    student = world.users["student_a1"]
    c = await client_for("teamlead_a1")
    outsider = world.users["student_b1"]  # не из команды A1: создание падает с 404

    r = await create_protocol(c, world.team_a1, [student.id, outsider.id])
    assert r.status_code == 404
    assert await texts_of(db, student) == []


async def test_task_from_protocol_notifies_assignee(client_for, world, db):
    lead, student = world.users["teamlead_a1"], world.users["student_a1"]
    c = await client_for("teamlead_a1")
    pid = (await create_protocol(c, world.team_a1, [student.id])).json()["id"]

    r = await c.post(f"{API}/protocols/{pid}/tasks", json={"name": "Сделать отчёт", "assignee_id": student.id})
    assert r.status_code == 201
    assert "Вас назначили ответственным по задаче: «Сделать отчёт» из протокола" in await texts_of(db, student)


async def test_task_from_protocol_without_assignee_is_ok_and_silent(client_for, world, db):
    student = world.users["student_a1"]
    c = await client_for("teamlead_a1")
    pid = (await create_protocol(c, world.team_a1, [student.id])).json()["id"]
    before = await texts_of(db, student)

    r = await c.post(f"{API}/protocols/{pid}/tasks", json={"name": "Без исполнителя"})
    assert r.status_code == 201
    assert await texts_of(db, student) == before
