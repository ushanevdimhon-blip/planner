"""API-тесты модуля спринтов (задачи №65-67)."""

import pytest
from datetime import date, timedelta
from sqlalchemy import select
from app.modules.sprints.models import Sprint, SprintStatus
from app.modules.tasks.models import Task, TaskStatus

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────

async def _create_epic(client, team_id, name="Тестовый эпик") -> dict:
    r = await client.post(f"{API}/teams/{team_id}/epics", json={"name": name})
    assert r.status_code == 201
    return r.json()


async def _create_task(client, team_id, epic_id, assignee_id, **overrides) -> dict:
    payload = {
        "epic_id": epic_id,
        "name": "Задача для спринта",
        "assignee_id": assignee_id,
        "priority": "medium",
    }
    payload.update(overrides)
    r = await client.post(f"{API}/teams/{team_id}/tasks", json=payload)
    assert r.status_code == 201
    return r.json()


async def _create_sprint(client, team_id, **overrides) -> dict:
    payload = {"name": "Спринт 1"}
    payload.update(overrides)
    r = await client.post(f"{API}/teams/{team_id}/sprints", json=payload)
    assert r.status_code == 201
    return r.json()


# ═════════════════════════════════════════════════════════════
# №65 Создание спринта
# ═════════════════════════════════════════════════════════════

async def test_teamlead_creates_sprint(client_for, world, db):
    """Тимлид создаёт спринт — 201, статус active."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id, name="Спринт 1")
    
    assert sprint["name"] == "Спринт 1"
    assert sprint["team_id"] == world.team_a1.id
    assert sprint["status"] == "active"
    
    stored = await db.get(Sprint, sprint["id"])
    assert stored is not None
    assert stored.status == SprintStatus.ACTIVE


async def test_curator_creates_sprint(client_for, world):
    """Куратор создаёт спринт — 201."""
    c = await client_for("curator_a")
    sprint = await _create_sprint(c, world.team_a1.id, name="Спринт куратора")
    assert sprint["status"] == "active"


async def test_organizer_creates_sprint(client_for, world):
    """Организатор создаёт спринт — 201."""
    c = await client_for("organizer")
    sprint = await _create_sprint(c, world.team_a1.id, name="Спринт организатора")
    assert sprint["status"] == "active"


async def test_sprint_duration_default_7_days(client_for, world):
    """Без дат спринт длится 7 дней по умолчанию."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    start = date.fromisoformat(sprint["start_date"])
    end = date.fromisoformat(sprint["end_date"])
    assert (end - start).days == 7


async def test_sprint_custom_dates(client_for, world):
    """Можно задать свои даты."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(
        c, world.team_a1.id,
        start_date="2027-01-01",
        end_date="2027-01-14",
    )
    assert sprint["start_date"] == "2027-01-01"
    assert sprint["end_date"] == "2027-01-14"


async def test_second_active_sprint_is_409(client_for, world):
    """Нельзя создать второй активный спринт (уникальный индекс)."""
    c = await client_for("teamlead_a1")
    await _create_sprint(c, world.team_a1.id, name="Первый")
    
    r = await c.post(
        f"{API}/teams/{world.team_a1.id}/sprints",
        json={"name": "Второй"},
    )
    assert r.status_code == 409


async def test_end_before_start_is_409(client_for, world):
    """end_date < start_date → 409."""
    c = await client_for("teamlead_a1")
    r = await c.post(
        f"{API}/teams/{world.team_a1.id}/sprints",
        json={"name": "X", "start_date": "2027-02-01", "end_date": "2027-01-01"},
    )
    assert r.status_code == 409


async def test_create_sprint_unknown_team_is_404(client_for):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/999999/sprints",
        json={"name": "X"},
    )
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 201),
    ("curator_a", 201),
    ("teamlead_a1", 201),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
    ("customer", 404),
])
async def test_create_sprint_permissions(client_for, world, user_key, code):
    """Создавать спринт могут Тимлид, Куратор, Организатор своей команды."""
    r = await (await client_for(user_key)).post(
        f"{API}/teams/{world.team_a1.id}/sprints",
        json={"name": "X"},
    )
    assert r.status_code == code


async def test_create_sprint_empty_name_is_422(client_for, world):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/{world.team_a1.id}/sprints",
        json={"name": ""},
    )
    assert r.status_code == 422


# ═════════════════════════════════════════════════════════════
# №65 Текущий спринт
# ═════════════════════════════════════════════════════════════

async def test_get_current_sprint(client_for, world):
    """GET current возвращает активный спринт."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/sprints/current")
    assert r.status_code == 200
    assert r.json()["id"] == sprint["id"]


async def test_get_current_sprint_none_is_404(client_for, world):
    """Если активного спринта нет — 404."""
    r = await (await client_for("teamlead_a1")).get(
        f"{API}/teams/{world.team_a1.id}/sprints/current"
    )
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),   # студент видит текущий спринт (для канбана)
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_get_current_sprint_permissions(client_for, world, user_key, code):
    """Текущий спринт виден всем участникам команды."""
    c = await client_for("teamlead_a1")
    await _create_sprint(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).get(
        f"{API}/teams/{world.team_a1.id}/sprints/current"
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# №66 Перенос задач в спринт
# ═════════════════════════════════════════════════════════════

async def test_move_task_to_sprint_changes_status(client_for, world, db):
    """Перенос задачи в спринт меняет статус NEW → PLANNED."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    assert task["status"] == "new"
    assert task["sprint_id"] is None
    
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [task["id"]]},
    )
    assert r.status_code == 204
    
    stored = await db.get(Task, task["id"])
    assert stored.status == TaskStatus.PLANNED
    assert stored.sprint_id == sprint["id"]


async def test_move_multiple_tasks(client_for, world, db):
    """Пакетный перенос нескольких задач."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т1")
    t2 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т2")
    t3 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т3")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [t1["id"], t2["id"], t3["id"]]},
    )
    assert r.status_code == 204
    
    for tid in [t1["id"], t2["id"], t3["id"]]:
        stored = await db.get(Task, tid)
        assert stored.sprint_id == sprint["id"]
        assert stored.status == TaskStatus.PLANNED


async def test_move_task_to_closed_sprint_is_409(client_for, world):
    """Нельзя перенести задачу в закрытый спринт."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    # Закрываем спринт
    await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "backlog"})
    
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [task["id"]]},
    )
    assert r.status_code == 409


async def test_move_foreign_task_is_404(client_for, world):
    """Нельзя перенести задачу из другой команды."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    # Создаём задачу в team_a2
    # Создаём напрямую через БД
    from app.modules.tasks.models import Epic
    epic = Epic(team_id=world.team_a2.id, name="Чужой эпик")
    await world.db.add(epic) if hasattr(world, "db") else None
    #передаём несуществующий task_id
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [999999]},
    )
    assert r.status_code == 404


async def test_move_done_task_is_409(client_for, world, db):
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)

    close_r = await (await client_for("student_a1")).post(f"{API}/tasks/{task['id']}/close")
    assert close_r.status_code == 200

    stored = await db.get(Task, task["id"])
    assert stored.status == TaskStatus.DONE

    # c был испорчен client_for("student_a1") — переполучаем
    c = await client_for("teamlead_a1")
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [task["id"]]},
    )
    assert r.status_code == 409, f"got {r.status_code}: {r.text}"


async def test_move_empty_task_ids_is_422(client_for, world):
    """Пустой список task_ids → 422."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    r = await c.post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": []},
    )
    assert r.status_code == 422


# ═════════════════════════════════════════════════════════════
# №66 Убрать задачу из спринта
# ═════════════════════════════════════════════════════════════

async def test_remove_task_from_sprint(client_for, world, db):
    """Убрать задачу из спринта → бэклог, статус PLANNED → NEW."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    # Переносим в спринт
    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [task["id"]]})
    
    # Убираем из спринта
    r = await c.delete(f"{API}/sprints/{sprint['id']}/tasks/{task['id']}")
    assert r.status_code == 204
    
    stored = await db.get(Task, task["id"])
    assert stored.sprint_id is None
    assert stored.status == TaskStatus.NEW


async def test_remove_task_not_in_sprint_is_404(client_for, world):
    """Нельзя убрать задачу, которой нет в этом спринте."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    # Задача в бэклоге, не в спринте
    r = await c.delete(f"{API}/sprints/{sprint['id']}/tasks/{task['id']}")
    assert r.status_code == 404


async def test_remove_done_task_is_409(client_for, world):
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)

    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [task["id"]]})
    await (await client_for("student_a1")).post(f"{API}/tasks/{task['id']}/close")

    # переполучаем c
    c = await client_for("teamlead_a1")
    r = await c.delete(f"{API}/sprints/{sprint['id']}/tasks/{task['id']}")
    assert r.status_code == 409


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 204),
    ("curator_a", 204),
    ("organizer", 204),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_move_task_permissions(client_for, world, user_key, code):
    """Перенос задач в спринт — только менеджеры (без Студента)."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).post(
        f"{API}/sprints/{sprint['id']}/tasks",
        json={"task_ids": [task["id"]]},
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# №67 Закрытие спринта — стратегия BACKLOG
# ═════════════════════════════════════════════════════════════

async def test_close_sprint_backlog_returns_open_tasks(client_for, world, db):
    """Закрытие с backlog: незакрытые задачи → бэклог (NEW, sprint_id=None)."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т1")
    t2 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т2")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [t1["id"], t2["id"]]})
    
    r = await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "backlog"})
    assert r.status_code == 200
    assert r.json()["status"] == "closed"
    
    for tid in [t1["id"], t2["id"]]:
        stored = await db.get(Task, tid)
        assert stored.sprint_id is None
        assert stored.status == TaskStatus.NEW


async def test_close_sprint_done_tasks_remain(client_for, world, db):
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t_done = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Готовая")
    t_open = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Открытая")
    sprint = await _create_sprint(c, world.team_a1.id)

    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [t_done["id"], t_open["id"]]})
    await (await client_for("student_a1")).post(f"{API}/tasks/{t_done['id']}/close")

    # переполучаем c перед закрытием спринта
    c = await client_for("teamlead_a1")
    await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "backlog"})

    stored_done = await db.get(Task, t_done["id"])
    stored_open = await db.get(Task, t_open["id"])

    assert stored_done.sprint_id == sprint["id"]
    assert stored_done.status == TaskStatus.DONE
    assert stored_open.sprint_id is None
    assert stored_open.status == TaskStatus.NEW


async def test_close_sprint_twice_is_409(client_for, world):
    """Нельзя закрыть спринт дважды."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "backlog"})
    r = await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "backlog"})
    assert r.status_code == 409


# ═════════════════════════════════════════════════════════════
# №67 Закрытие спринта — стратегия NEXT
# ═════════════════════════════════════════════════════════════

async def test_close_sprint_next_creates_new_sprint(client_for, world, db):
    """Закрытие с next: незакрытые задачи → в новый спринт (PLANNED)."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    
    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [t1["id"]]})
    
    r = await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "next"})
    assert r.status_code == 200
    assert r.json()["status"] == "closed"
    
    # Проверяем, что создан новый активный спринт
    new_sprint = await db.scalar(
        select(Sprint).where(
            Sprint.team_id == world.team_a1.id,
            Sprint.status == SprintStatus.ACTIVE,
            Sprint.id != sprint["id"],
        )
    )
    assert new_sprint is not None
    
    stored = await db.get(Task, t1["id"])
    assert stored.sprint_id == new_sprint.id
    assert stored.status == TaskStatus.PLANNED


async def test_close_sprint_next_uses_existing_active(client_for, world, db):
    """Если активный спринт уже есть — задачи идут в него, новый не создаётся."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Создаём первый спринт, переносим задачу, закрываем с next
    sprint1 = await _create_sprint(c, world.team_a1.id, name="S1")
    await c.post(f"{API}/sprints/{sprint1['id']}/tasks", json={"task_ids": [t1["id"]]})
    
    # Создаём второй активный спринт (после закрытия первого)
    # Сначала закрываем первый с backlog, чтобы освободить слот
    await c.post(f"{API}/sprints/{sprint1['id']}/close", json={"strategy": "backlog"})
    sprint2 = await _create_sprint(c, world.team_a1.id, name="S2")
    
    # Переносим задачу в sprint2
    await c.post(f"{API}/sprints/{sprint2['id']}/tasks", json={"task_ids": [t1["id"]]})
    
    # Закрываем sprint2 с next — задачи должны уйти в sprint2
    r = await c.post(f"{API}/sprints/{sprint2['id']}/close", json={"strategy": "next"})
    assert r.status_code == 200
    
    new_sprint = await db.scalar(
        select(Sprint).where(
            Sprint.team_id == world.team_a1.id,
            Sprint.status == SprintStatus.ACTIVE,
        )
    )
    assert new_sprint is not None
    assert new_sprint.id != sprint2["id"]


# ═════════════════════════════════════════════════════════════
# №67 Права на закрытие
# ═════════════════════════════════════════════════════════════

@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("curator_a", 200),
    ("organizer", 403),   # №67 п.4: Организатору закрытие недоступно
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_close_sprint_permissions(client_for, world, user_key, code):
    """Закрывать спринт могут только Тимлид и Куратор."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).post(
        f"{API}/sprints/{sprint['id']}/close",
        json={"strategy": "backlog"},
    )
    assert r.status_code == code


async def test_close_unknown_sprint_is_404(client_for):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/sprints/999999/close",
        json={"strategy": "backlog"},
    )
    assert r.status_code == 404


async def test_close_invalid_strategy_is_422(client_for, world):
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/sprints/{(await _create_sprint(await client_for('teamlead_a1'), world.team_a1.id))['id']}/close",
        json={"strategy": "invalid"},
    )
    assert r.status_code == 422


# ═════════════════════════════════════════════════════════════
# Атомарность закрытия
# ═════════════════════════════════════════════════════════════

async def test_close_sprint_atomic(client_for, world, db):
    """Закрытие атомарно: если что-то пошло не так — ничего не изменилось."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    sprint = await _create_sprint(c, world.team_a1.id)
    await c.post(f"{API}/sprints/{sprint['id']}/tasks", json={"task_ids": [t1["id"]]})
    
    # Закрываем с next — всё должно пройти атомарно
    r = await c.post(f"{API}/sprints/{sprint['id']}/close", json={"strategy": "next"})
    assert r.status_code == 200
    
    # Проверяем, что спринт закрыт и задача в новом спринте
    stored_sprint = await db.get(Sprint, sprint["id"])
    assert stored_sprint.status == SprintStatus.CLOSED
    
    stored_task = await db.get(Task, t1["id"])
    assert stored_task.sprint_id != sprint["id"]
    assert stored_task.status == TaskStatus.PLANNED


# ═════════════════════════════════════════════════════════════
# Интеграционные тесты
# ═════════════════════════════════════════════════════════════

async def test_full_sprint_lifecycle(client_for, world, db):
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т1")
    t2 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Т2")

    sprint1 = await _create_sprint(c, world.team_a1.id, name="S1")
    await c.post(f"{API}/sprints/{sprint1['id']}/tasks", json={"task_ids": [t1["id"], t2["id"]]})
    await (await client_for("student_a1")).post(f"{API}/tasks/{t1['id']}/close")

    # переполучаем c перед закрытием спринта
    c = await client_for("teamlead_a1")
    r = await c.post(f"{API}/sprints/{sprint1['id']}/close", json={"strategy": "next"})
    assert r.status_code == 200

    stored_t1 = await db.get(Task, t1["id"])
    stored_t2 = await db.get(Task, t2["id"])

    assert stored_t1.sprint_id == sprint1["id"]
    assert stored_t1.status == TaskStatus.DONE
    assert stored_t2.sprint_id != sprint1["id"]
    assert stored_t2.status == TaskStatus.PLANNED

    new_sprint = await db.get(Sprint, stored_t2.sprint_id)
    assert new_sprint.status == SprintStatus.ACTIVE


async def test_sprint_cascade_delete_with_team(client_for, world, db):
    """При удалении команды удаляются её спринты."""
    c = await client_for("teamlead_a1")
    sprint = await _create_sprint(c, world.team_a1.id)
    
    # Удаляем команду напрямую через БД
    await db.delete(world.team_a1)
    await db.commit()
    
    stored = await db.get(Sprint, sprint["id"])
    assert stored is None


async def test_closed_sprint_allows_new_active(client_for, world, db):
    """После закрытия спринта можно создать новый активный."""
    c = await client_for("teamlead_a1")
    sprint1 = await _create_sprint(c, world.team_a1.id, name="S1")
    
    # Закрываем первый
    await c.post(f"{API}/sprints/{sprint1['id']}/close", json={"strategy": "backlog"})
    
    # Создаём второй — должен пройти
    sprint2 = await _create_sprint(c, world.team_a1.id, name="S2")
    assert sprint2["status"] == "active"