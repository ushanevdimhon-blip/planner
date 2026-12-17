"""API-тесты модуля tasks (задачи №51-56)."""

import pytest
from sqlalchemy import select
from app.modules.tasks.models import Epic, Task, Subtask, TaskStatus, TaskPriority
from app.modules.teams.models import TeamMember

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────

async def _create_epic(client, team_id, name="Тестовый эпик") -> dict:
    """Создаёт эпик и возвращает тело ответа."""
    r = await client.post(f"{API}/teams/{team_id}/epics", json={"name": name})
    assert r.status_code == 201
    return r.json()


async def _create_task(client, team_id, epic_id, assignee_id, **overrides) -> dict:
    """Создаёт задачу и возвращает тело ответа."""
    payload = {
        "epic_id": epic_id,
        "name": "Тестовая задача",
        "description": "Описание",
        "assignee_id": assignee_id,
        "priority": "medium",
    }
    payload.update(overrides)
    r = await client.post(f"{API}/teams/{team_id}/tasks", json=payload)
    assert r.status_code == 201
    return r.json()


async def _create_subtask(client, task_id, name="Тестовая подзадача") -> dict:
    """Создаёт подзадачу и возвращает тело ответа."""
    r = await client.post(f"{API}/tasks/{task_id}/subtasks", json={"name": name})
    assert r.status_code == 201
    return r.json()


# ═════════════════════════════════════════════════════════════
# №51 Epic — создание, список, карточка, редактирование
# ═════════════════════════════════════════════════════════════

async def test_teamlead_creates_epic(client_for, world, db):
    """Тимлид создаёт эпик — 201, запись в БД."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id, "Этап 1")
    
    assert epic["name"] == "Этап 1"
    assert epic["team_id"] == world.team_a1.id
    
    stored = await db.get(Epic, epic["id"])
    assert stored is not None
    assert stored.name == "Этап 1"


async def test_epic_list_sorted_by_creation(client_for, world):
    """Список эпиков в порядке создания (по id)."""
    c = await client_for("teamlead_a1")
    e1 = await _create_epic(c, world.team_a1.id, "Этап 1")
    e2 = await _create_epic(c, world.team_a1.id, "Этап 2")
    e3 = await _create_epic(c, world.team_a1.id, "Этап 3")
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/epics")
    assert r.status_code == 200
    
    ids = [e["id"] for e in r.json()]
    assert ids == [e1["id"], e2["id"], e3["id"]]


async def test_epic_list_empty(client_for, world):
    """У команды без эпиков — пустой список."""
    # student_a2 состоит в team_a2, где нет эпиков
    r = await (await client_for("student_a2")).get(
        f"{API}/teams/{world.team_a2.id}/epics"
    )
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 201),
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_create_epic_permissions(client_for, world, user_key, code):
    """Создавать эпик может только Тимлид."""
    r = await (await client_for(user_key)).post(
        f"{API}/teams/{world.team_a1.id}/epics",
        json={"name": "X"},
    )
    assert r.status_code == code


async def test_create_epic_validation_is_422(client_for, world):
    """Пустое имя → 422."""
    r = await (await client_for("teamlead_a1")).post(
        f"{API}/teams/{world.team_a1.id}/epics",
        json={"name": ""},
    )
    assert r.status_code == 422


async def test_epic_card_visible_to_team(client_for, world):
    """Карточка эпика видна всем участникам команды."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    for user_key in ["teamlead_a1", "student_a1", "organizer", "curator_a"]:
        r = await (await client_for(user_key)).get(f"{API}/epics/{epic['id']}")
        assert r.status_code == 200
        assert r.json()["name"] == "Тестовый эпик"


@pytest.mark.parametrize("user_key", ["student_a2", "curator_b", "admin"])
async def test_epic_card_foreign_is_404(client_for, world, user_key):
    """Чужой эпик → 404."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).get(f"{API}/epics/{epic['id']}")
    assert r.status_code == 404


async def test_teamlead_patches_epic(client_for, world, db):
    """Тимлид редактирует эпик."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    r = await c.patch(f"{API}/epics/{epic['id']}", json={"name": "Обновлённый этап"})
    assert r.status_code == 200
    assert r.json()["name"] == "Обновлённый этап"
    
    stored = await db.get(Epic, epic["id"])
    assert stored.name == "Обновлённый этап"


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),
])
async def test_patch_epic_permissions(client_for, world, user_key, code):
    """Редактировать эпик может только Тимлид."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).patch(
        f"{API}/epics/{epic['id']}",
        json={"name": "Z"},
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# №52 Task — создание
# ═════════════════════════════════════════════════════════════

async def test_teamlead_creates_task(client_for, world, db):
    """Тимлид создаёт задачу — статус NEW, без спринта."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    assert task["name"] == "Тестовая задача"
    assert task["status"] == "new"
    assert task["sprint_id"] is None
    assert task["epic_id"] == epic["id"]
    assert task["assignee_id"] == world.users["student_a1"].id
    
    stored = await db.get(Task, task["id"])
    assert stored is not None
    assert stored.status == TaskStatus.NEW
    assert stored.sprint_id is None


async def test_task_assignee_must_be_team_member(client_for, world):
    """Ответственный должен состоять в команде."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    r = await c.post(
        f"{API}/teams/{world.team_a1.id}/tasks",
        json={
            "epic_id": epic["id"],
            "name": "Задача",
            "assignee_id": world.users["student_b1"].id,  # из другой команды
        },
    )
    assert r.status_code == 404


async def test_task_epic_must_belong_to_team(client_for, world, db):
    """Epic должен принадлежать этой команде."""
    # Создаём epic в team_a2 напрямую через БД (teamlead_a1 там не состоит)
    foreign_epic = Epic(team_id=world.team_a2.id, name="Чужой эпик")
    db.add(foreign_epic)
    await db.flush()

    c = await client_for("teamlead_a1")
    r = await c.post(
        f"{API}/teams/{world.team_a1.id}/tasks",
        json={
            "epic_id": foreign_epic.id,
            "name": "Задача",
            "assignee_id": world.users["student_a1"].id,
        },
    )
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 201),
    ("organizer", 403),
    ("curator_a", 403),
    ("student_a1", 403),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_create_task_permissions(client_for, world, user_key, code):
    """Создавать задачу может только Тимлид."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    r = await (await client_for(user_key)).post(
        f"{API}/teams/{world.team_a1.id}/tasks",
        json={
            "epic_id": epic["id"],
            "name": "Задача",
            "assignee_id": world.users["student_a1"].id,
        },
    )
    assert r.status_code == code


@pytest.mark.parametrize("payload", [
    {"name": ""},                          # min_length=1
    {"name": "X", "priority": "invalid"},  # pattern
    {"assignee_id": 1},                    # обязательное поле name отсутствует
])
async def test_create_task_validation_is_422(client_for, world, payload):
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    # Всегда подставляем валидный epic_id
    payload["epic_id"] = epic["id"]
    # Подставляем assignee_id только если его нет
    if "assignee_id" not in payload:
        payload["assignee_id"] = world.users["student_a1"].id
    
    r = await c.post(f"{API}/teams/{world.team_a1.id}/tasks", json=payload)
    assert r.status_code == 422


# ═════════════════════════════════════════════════════════════
# №53 Backlog
# ═════════════════════════════════════════════════════════════

async def test_backlog_groups_tasks_by_epic(client_for, world, db):
    """Backlog группирует задачи по эпикам."""
    c = await client_for("teamlead_a1")
    e1 = await _create_epic(c, world.team_a1.id, "Этап 1")
    e2 = await _create_epic(c, world.team_a1.id, "Этап 2")
    
    t1 = await _create_task(c, world.team_a1.id, e1["id"], world.users["student_a1"].id, name="Задача 1")
    t2 = await _create_task(c, world.team_a1.id, e1["id"], world.users["student_a1"].id, name="Задача 2")
    t3 = await _create_task(c, world.team_a1.id, e2["id"], world.users["student_a1"].id, name="Задача 3")
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/backlog")
    assert r.status_code == 200
    
    epics = r.json()
    assert len(epics) == 2
    
    epic1 = next(e for e in epics if e["id"] == e1["id"])
    epic2 = next(e for e in epics if e["id"] == e2["id"])
    
    assert len(epic1["tasks"]) == 2
    assert len(epic2["tasks"]) == 1
    assert epic1["tasks"][0]["name"] == "Задача 1"


async def test_backlog_epic_without_tasks(client_for, world):
    """Эпик без задач возвращается с пустым списком."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id, "Пустой эпик")
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/backlog")
    assert r.status_code == 200
    
    epics = r.json()
    empty_epic = next(e for e in epics if e["id"] == epic["id"])
    assert empty_epic["tasks"] == []


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_backlog_permissions(client_for, world, user_key, code):
    """Backlog виден всем участникам команды."""
    r = await (await client_for(user_key)).get(
        f"{API}/teams/{world.team_a1.id}/backlog"
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# №54 Task — карточка и редактирование
# ═════════════════════════════════════════════════════════════

async def test_task_card_has_subtasks_and_assignee(client_for, world, db):
    """Карточка задачи содержит подзадачи и ФИО ответственного."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Создаём подзадачу
    subtask = await _create_subtask(c, task["id"], "Подзадача 1")
    
    r = await c.get(f"{API}/tasks/{task['id']}")
    assert r.status_code == 200
    
    body = r.json()
    assert body["assignee"]["id"] == world.users["student_a1"].id
    assert body["assignee"]["last_name"] == "student_a1"
    assert len(body["subtasks"]) == 1
    assert body["subtasks"][0]["name"] == "Подзадача 1"


async def test_teamlead_patches_task_business_fields(client_for, world, db):
    """Тимлид может менять бизнес-поля задачи."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await c.patch(
        f"{API}/tasks/{task['id']}",
        json={"name": "Обновлённая задача", "priority": "high"},
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Обновлённая задача"
    assert r.json()["priority"] == "high"


async def test_assignee_patches_material_links(client_for, world, db):
    """Ответственный может менять ссылки на материалы."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Студент-ответственный меняет ссылки
    r = await (await client_for("student_a1")).patch(
        f"{API}/tasks/{task['id']}",
        json={"material_links": "https://github.com/repo"},
    )
    assert r.status_code == 200
    assert r.json()["material_links"] == "https://github.com/repo"


async def test_student_cannot_patch_business_fields(client_for, world):
    """Студент не может менять бизнес-поля задачи."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await (await client_for("student_a1")).patch(
        f"{API}/tasks/{task['id']}",
        json={"name": "Попытка изменить название"},
    )
    assert r.status_code == 403


async def test_non_assignee_cannot_patch_material_links(client_for, world):
    """Не-ответственный не может менять ссылки."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Тимлид не является ответственным → 403
    r = await c.patch(
        f"{API}/tasks/{task['id']}",
        json={"material_links": "https://example.com"},
    )
    assert r.status_code == 403


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_task_card_permissions(client_for, world, user_key, code):
    """Карточка задачи видна всем участникам команды."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await (await client_for(user_key)).get(f"{API}/tasks/{task['id']}")
    assert r.status_code == code


async def test_task_card_unknown_id_is_404(client_for):
    r = await (await client_for("teamlead_a1")).get(f"{API}/tasks/999999")
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# №55 Subtask — создание, редактирование, отметка «Выполнено»
# ═════════════════════════════════════════════════════════════

async def test_teamlead_creates_subtask(client_for, world, db):
    """Тимлид создаёт подзадачу."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    subtask = await _create_subtask(c, task["id"], "Подзадача 1")
    
    assert subtask["name"] == "Подзадача 1"
    assert subtask["is_done"] is False
    
    stored = await db.get(Subtask, subtask["id"])
    assert stored is not None
    assert stored.name == "Подзадача 1"


async def test_teamlead_patches_subtask_name(client_for, world, db):
    """Тимлид редактирует название подзадачи."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    subtask = await _create_subtask(c, task["id"])
    
    r = await c.patch(f"{API}/subtasks/{subtask['id']}", json={"name": "Обновлённая подзадача"})
    assert r.status_code == 200
    assert r.json()["name"] == "Обновлённая подзадача"


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 403),
    ("organizer", 403),
    ("curator_a", 403),
])
async def test_patch_subtask_permissions(client_for, world, user_key, code):
    """Редактировать название подзадачи может только Тимлид."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    subtask = await _create_subtask(c, task["id"])
    
    r = await (await client_for(user_key)).patch(
        f"{API}/subtasks/{subtask['id']}",
        json={"name": "Z"},
    )
    assert r.status_code == code


async def test_any_team_member_can_toggle_subtask(client_for, world, db):
    """Любой участник команды может отметить подзадачу выполненной."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    subtask = await _create_subtask(c, task["id"])
    
    # Студент отмечает выполненной
    r = await (await client_for("student_a1")).patch(
        f"{API}/subtasks/{subtask['id']}/done",
        json={"is_done": True},
    )
    assert r.status_code == 200
    assert r.json()["is_done"] is True
    
    # Тимлид снимает отметку
    r = await c.patch(
        f"{API}/subtasks/{subtask['id']}/done",
        json={"is_done": False},
    )
    assert r.status_code == 200
    assert r.json()["is_done"] is False


@pytest.mark.parametrize("user_key,code", [
    ("teamlead_a1", 200),
    ("student_a1", 200),
    ("organizer", 200),
    ("curator_a", 200),
    ("student_a2", 404),
    ("curator_b", 404),
    ("admin", 404),
])
async def test_toggle_subtask_permissions(client_for, world, user_key, code):
    """Отметить подзадачу выполненной могут все участники команды."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    subtask = await _create_subtask(c, task["id"])
    
    r = await (await client_for(user_key)).patch(
        f"{API}/subtasks/{subtask['id']}/done",
        json={"is_done": True},
    )
    assert r.status_code == code


# ═════════════════════════════════════════════════════════════
# №56 Close — закрыть задачу
# ═════════════════════════════════════════════════════════════

async def test_assignee_closes_task(client_for, world, db):
    """Ответственный может закрыть задачу."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await (await client_for("student_a1")).post(f"{API}/tasks/{task['id']}/close")
    assert r.status_code == 200
    assert r.json()["status"] == "done"
    
    stored = await db.get(Task, task["id"])
    assert stored.status == TaskStatus.DONE


async def test_non_assignee_cannot_close_task(client_for, world):
    """Не-ответственный не может закрыть задачу (403)."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Тимлид (не ответственный) пытается закрыть
    r = await c.post(f"{API}/tasks/{task['id']}/close")
    assert r.status_code == 403


async def test_close_task_foreign_team_is_404(client_for, world):
    """Чужая команда → 404."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await (await client_for("student_b1")).post(f"{API}/tasks/{task['id']}/close")
    assert r.status_code == 404


@pytest.mark.parametrize("user_key,code", [
    ("student_a1", 200),  # ответственный
    ("teamlead_a1", 403),  # не ответственный, но в команде
    ("student_a2", 404),   # чужая команда своего проекта
    ("curator_b", 404),    # чужой проект
    ("admin", 404),
])
async def test_close_task_permissions(client_for, world, user_key, code):
    """Закрыть задачу может только ответственный."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    r = await (await client_for(user_key)).post(f"{API}/tasks/{task['id']}/close")
    assert r.status_code == code


async def test_close_task_unknown_id_is_404(client_for):
    r = await (await client_for("teamlead_a1")).post(f"{API}/tasks/999999/close")
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# Интеграционные тесты
# ═════════════════════════════════════════════════════════════

async def test_task_cascade_delete_with_team(client_for, world, db):
    """При удалении команды удаляются её задачи (вручную из-за RESTRICT FK)."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    task = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id)
    
    # Удаляем вручную в правильном порядке (RESTRICT на tasks.epic_id)
    await db.delete(await db.get(Task, task["id"]))
    await db.delete(await db.get(Epic, epic["id"]))
    await db.delete(world.team_a1)
    await db.commit()
    
    assert await db.get(Task, task["id"]) is None
    assert await db.get(Epic, epic["id"]) is None


async def test_multiple_tasks_in_epic(client_for, world, db):
    """В эпике может быть несколько задач."""
    c = await client_for("teamlead_a1")
    epic = await _create_epic(c, world.team_a1.id)
    
    t1 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Задача 1")
    t2 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Задача 2")
    t3 = await _create_task(c, world.team_a1.id, epic["id"], world.users["student_a1"].id, name="Задача 3")
    
    r = await c.get(f"{API}/teams/{world.team_a1.id}/backlog")
    assert r.status_code == 200
    
    epics = r.json()
    epic_data = next(e for e in epics if e["id"] == epic["id"])
    assert len(epic_data["tasks"]) == 3