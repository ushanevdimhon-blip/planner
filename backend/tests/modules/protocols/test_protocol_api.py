"""API-тесты модуля протоколов (задачи №77-80)."""

import pytest
from datetime import datetime, timedelta
from sqlalchemy import select
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.tasks.models import Task, Epic

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────

async def _create_protocol(client, team_id, **overrides) -> dict:
    """Создаёт протокол и возвращает тело ответа."""
    payload = {
        "topic": "Тестовое собрание",
        "meeting_date": (datetime.utcnow() + timedelta(days=1)).isoformat(),
        "participant_ids": [],
    }
    payload.update(overrides)
    r = await client.post(f"{API}/teams/{team_id}/protocols", json=payload)
    assert r.status_code == 201
    return r.json()


# ═════════════════════════════════════════════════════════════
# POST /teams/{team_id}/protocols — создание (задача №77)
# ═════════════════════════════════════════════════════════════

async def test_teamlead_creates_protocol(client_for, world, db):
    """Тимлид создаёт протокол — 201, запись в БД."""
    c = await client_for("teamlead_a1")
    body = await _create_protocol(c, world.team_a1.id)
    
    assert body["topic"] == "Тестовое собрание"
    assert body["team_id"] == world.team_a1.id
    assert body["participants_count"] == 0
    assert body["tasks_count"] == 0
    
    # Проверка, что реально записалось в БД
    protocol = await db.get(Protocol, body["id"])
    assert protocol is not None
    assert protocol.topic == "Тестовое собрание"


async def test_teamlead_creates_protocol_with_participants(client_for, world, db):
    """Тимлид создаёт протокол с участниками."""
    c = await client_for("teamlead_a1")
    body = await _create_protocol(
        c, world.team_a1.id,
        participant_ids=[world.users["student_a1"].id, world.users["teamlead_a1"].id]
    )
    
    assert body["participants_count"] == 2
    
    # Проверка участников в БД
    participants = await db.scalars(
        select(ProtocolParticipant.user_id).where(ProtocolParticipant.protocol_id == body["id"])
    )
    assert set(participants.all()) == {
        world.users["student_a1"].id,
        world.users["teamlead_a1"].id,
    }


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),  # чужая команда своего проекта
    ("curator_b", 404),   # чужой проект
    ("student_b1", 404),  # чужой проект
    ("admin", 404),
    ("customer", 404),
])
async def test_create_protocol_permissions(client_for, world, user_key, code):
    """Создавать протокол может только Тимлид."""
    r = await (await client_for(user_key)).post(
        f"{API}/teams/{world.team_a1.id}/protocols",
        json={"topic": "X", "meeting_date": "2027-01-01T10:00:00"},
    )
    assert r.status_code == code


async def test_create_protocol_unknown_team_is_404(client_for):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/999999/protocols",
        json={"topic": "X", "meeting_date": "2027-01-01T10:00:00"},
    )
    assert r.status_code == 404


@pytest.mark.parametrize("payload", [
    {"topic": "", "meeting_date": "2027-01-01T10:00:00"},
    {"topic": "    ", "meeting_date": "2027-01-01T10:00:00"},
    {"topic": "a" * 201, "meeting_date": "2027-01-01T10:00:00"},
    {"meeting_date": "2027-01-01T10:00:00"},  # нет topic
    {"topic": "X"},  # нет meeting_date
    {"topic": "X", "meeting_date": "не-дата"},
])
async def test_create_protocol_validation_is_422(client_for, world, payload):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/{world.team_a1.id}/protocols", json=payload
    )
    assert r.status_code == 422


async def test_create_protocol_participant_not_in_team_is_404(client_for, world):
    """Участник не состоит в команде → 404."""
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/{world.team_a1.id}/protocols",
        json={
            "topic": "X",
            "meeting_date": "2027-01-01T10:00:00",
            "participant_ids": [world.users["student_b1"].id],  # из другой команды
        },
    )
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# GET /teams/{team_id}/protocols — список (задача №79)
# ═════════════════════════════════════════════════════════════

async def test_list_protocols_sorted_by_date_desc(client_for, world, db):
    """Список отсортирован по meeting_date убывания."""
    # Создаём два протокола с разными датами
    c = await client_for("teamlead_a1")
    p1 = await _create_protocol(
        c, world.team_a1.id,
        meeting_date="2027-01-01T10:00:00"
    )
    p2 = await _create_protocol(
        c, world.team_a1.id,
        meeting_date="2027-02-01T10:00:00"
    )
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/protocols")
    assert r.status_code == 200
    
    ids = [p["id"] for p in r.json()]
    assert ids == [p2["id"], p1["id"]]  # более свежий первый


async def test_list_protocols_empty(client_for, world):
    """У команды без протоколов — пустой список."""
    # student_a2 состоит в team_a2, где нет протоколов
    r = await (await client_for("student_a2")).get(
        f"{API}/teams/{world.team_a2.id}/protocols"
    )
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),  # чужая команда своего проекта
    ("curator_b", 404),   # чужой проект
    ("admin", 404),
    ("customer", 404),
])
async def test_list_protocols_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).get(
        f"{API}/teams/{world.team_a1.id}/protocols"
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# GET /protocols/{protocol_id} — карточка (задача №79)
# ═════════════════════════════════════════════════════════════

async def test_get_protocol_detail(client_for, world, db):
    """Карточка протокола содержит участников и задачи."""
    c = await client_for("teamlead_a1")
    
    # Создаём протокол с участниками
    protocol = await _create_protocol(
        c, world.team_a1.id,
        topic="Важное собрание",
        participant_ids=[world.users["student_a1"].id]
    )
    
    r = await c.get(f"{API}/protocols/{protocol['id']}")
    assert r.status_code == 200
    
    body = r.json()
    assert body["topic"] == "Важное собрание"
    assert body["participants_count"] == 1
    assert len(body["participants"]) == 1
    assert body["participants"][0]["user_id"] == world.users["student_a1"].id
    assert body["tasks"] == []


async def test_get_protocol_with_tasks(client_for, world, db):
    """Карточка протокола содержит задачи, созданные из него."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    # Создаём задачу из протокола
    task = await _create_task_from_protocol(c, protocol["id"])
    
    r = await c.get(f"{API}/protocols/{protocol['id']}")
    assert r.status_code == 200
    
    body = r.json()
    assert body["tasks_count"] == 1
    assert len(body["tasks"]) == 1
    assert body["tasks"][0]["id"] == task["id"]
    assert body["tasks"][0]["name"] == "Задача из протокола"


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_get_protocol_permissions(client_for, world, user_key, code):
    """Создаём протокол в team_a1, проверяем доступ."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).get(f"{API}/protocols/{protocol['id']}")
    assert r.status_code == code


async def test_get_protocol_unknown_id_is_404(client_for):
    r = await (await client_for("teamlead_a1")).get(f"{API}/protocols/999999")
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# PATCH /protocols/{protocol_id} — редактирование (задача №78)
# ═════════════════════════════════════════════════════════════

async def test_teamlead_patches_protocol(client_for, world, db):
    """Тимлид редактирует протокол."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await c.patch(
        f"{API}/protocols/{protocol['id']}",
        json={"topic": "Обновлённая тема", "conclusions": "Выводы"},
    )
    assert r.status_code == 200
    assert r.json()["topic"] == "Обновлённая тема"
    assert r.json()["conclusions"] == "Выводы"
    
    # Проверка в БД
    stored = await db.get(Protocol, protocol["id"])
    assert stored.topic == "Обновлённая тема"
    assert stored.conclusions == "Выводы"


async def test_teamlead_updates_participants(client_for, world, db):
    """Тимлид обновляет список участников."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(
        c, world.team_a1.id,
        participant_ids=[world.users["student_a1"].id]
    )
    
    r = await c.patch(
        f"{API}/protocols/{protocol['id']}",
        json={"participant_ids": [world.users["teamlead_a1"].id]},
    )
    assert r.status_code == 200
    assert r.json()["participants_count"] == 1
    
    # Проверка в БД
    participants = await db.scalars(
        select(ProtocolParticipant.user_id).where(ProtocolParticipant.protocol_id == protocol["id"])
    )
    assert set(participants.all()) == {world.users["teamlead_a1"].id}


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_patch_protocol_permissions(client_for, world, user_key, code):
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).patch(
        f"{API}/protocols/{protocol['id']}",
        json={"topic": "Z"},
    )
    assert r.status_code == code


async def test_patch_protocol_empty_body_is_200(client_for, world):
    """Пустой PATCH — валиден (ничего не меняется)."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await c.patch(f"{API}/protocols/{protocol['id']}", json={})
    assert r.status_code == 200


async def test_patch_protocol_unknown_id_is_404(client_for):
    r = await (await client_for("teamlead_a1")).patch(
        f"{API}/protocols/999999",
        json={"topic": "Z"},
    )
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# POST /protocols/{protocol_id}/tasks — задача из протокола (задача №80)
# ═════════════════════════════════════════════════════════════

async def _create_task_from_protocol(client, protocol_id, **overrides) -> dict:
    payload = {
        "name": "Задача из протокола",
        "description": "Описание",
        "priority": "medium",
    }
    payload.update(overrides)
    r = await client.post(f"{API}/protocols/{protocol_id}/tasks", json=payload)
    assert r.status_code == 201
    return r.json()


async def test_teamlead_creates_task_from_protocol(client_for, world, db):
    """Тимлид создаёт задачу из протокола."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    task = await _create_task_from_protocol(c, protocol["id"])
    
    assert task["name"] == "Задача из протокола"
    assert task["team_id"] == world.team_a1.id
    assert task["protocol_id"] == protocol["id"]
    assert task["status"] == "new"
    assert task["priority"] == "medium"
    
    # Проверка в БД
    stored = await db.get(Task, task["id"])
    assert stored is not None
    assert stored.protocol_id == protocol["id"]
    assert "из протокола" in stored.tags


async def test_task_from_protocol_with_assignee(client_for, world, db):
    """Задача из протокола с исполнителем (участником протокола)."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(
        c, world.team_a1.id,
        participant_ids=[world.users["student_a1"].id]
    )
    
    task = await _create_task_from_protocol(
        c, protocol["id"],
        assignee_id=world.users["student_a1"].id
    )
    
    assert task["assignee_id"] == world.users["student_a1"].id


async def test_task_from_protocol_assignee_not_participant_is_404(client_for, world):
    """Исполнитель не является участником протокола → 404."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await c.post(
        f"{API}/protocols/{protocol['id']}/tasks",
        json={
            "name": "Задача",
            "assignee_id": world.users["student_b1"].id,  # не участник
        },
    )
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_create_task_from_protocol_permissions(client_for, world, user_key, code):
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).post(
        f"{API}/protocols/{protocol['id']}/tasks",
        json={"name": "Задача"},
    )
    assert r.status_code == code


async def test_create_task_from_protocol_unknown_protocol_is_404(client_for):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/protocols/999999/tasks",
        json={"name": "Задача"},
    )
    assert r.status_code == 404


@pytest.mark.parametrize("payload", [
    {"name": ""},
    {"name": "    "},
    {"name": "a" * 201},
    {"name": "X", "priority": "invalid"},
    {},  # нет name
])
async def test_create_task_from_protocol_validation_is_422(client_for, world, payload):
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    r = await c.post(f"{API}/protocols/{protocol['id']}/tasks", json=payload)
    assert r.status_code == 422


# ═════════════════════════════════════════════════════════════
# Интеграционные тесты
# ═════════════════════════════════════════════════════════════

async def test_protocol_cascade_delete_with_team(client_for, world, db):
    """При удалении команды удаляются её протоколы."""
    c = await client_for("teamlead_a1")
    protocol = await _create_protocol(c, world.team_a1.id)
    
    # Удаляем команду напрямую через БД (CASCADE в модели Protocol)
    await db.delete(world.team_a1)
    await db.commit()
    
    # Протокол должен удалиться
    stored = await db.get(Protocol, protocol["id"])
    assert stored is None


async def test_multiple_protocols_in_team(client_for, world, db):
    """В команде может быть несколько протоколов."""
    c = await client_for("teamlead_a1")
    
    p1 = await _create_protocol(c, world.team_a1.id, topic="Протокол 1")
    p2 = await _create_protocol(c, world.team_a1.id, topic="Протокол 2")
    p3 = await _create_protocol(c, world.team_a1.id, topic="Протокол 3")
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/protocols")
    assert r.status_code == 200
    assert len(r.json()) == 3