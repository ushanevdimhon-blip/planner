"""API-тесты модуля projects (задачи №28 и №29)."""

import pytest
from datetime import date
from sqlalchemy import select

from app.modules.projects.models import Project

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ─────────────────────────────────────────────────────────────
# Вспомогательные функции
# ─────────────────────────────────────────────────────────────

def _valid_payload(world, **overrides) -> dict:
    """Базовый валидный payload для создания проекта."""
    payload = {
        "name": "Новый проект",
        "description": "Описание",
        "start_date": "2027-01-01",
        "end_date": "2027-06-30",
        "goal": "Цель",
        "curator_id": world.users["curator_a"].id,
    }
    payload.update(overrides)
    return payload


# ═════════════════════════════════════════════════════════════
# POST /projects — создание
# ═════════════════════════════════════════════════════════════

async def test_organizer_creates_project(client_for, world, db):
    c = await client_for("organizer")
    r = await c.post(f"{API}/projects", json=_valid_payload(world))
    assert r.status_code == 201

    body = r.json()
    assert body["name"] == "Новый проект"
    assert body["organizer_id"] == world.users["organizer"].id
    assert body["curator_id"] == world.users["curator_a"].id
    assert body["start_date"] == "2027-01-01"
    assert body["end_date"] == "2027-06-30"

    # Проверка, что реально записалось в БД
    stored = await db.get(Project, body["id"])
    assert stored is not None
    assert stored.name == "Новый проект"


async def test_create_project_without_curator(client_for, world):
    """curator_id опционален — можно создать проект без куратора."""
    r = await (await client_for("organizer")).post(
        f"{API}/projects",
        json=_valid_payload(world, curator_id=None),
    )
    assert r.status_code == 201
    assert r.json()["curator_id"] is None


@pytest.mark.parametrize("user_key,code", [
    ("curator_a", 403),
    ("teamlead_a1", 403),
    ("student_a1", 403),
    ("student_new", 403),
    ("admin", 403),
    ("customer", 403),
])
async def test_create_project_permissions(client_for, world, user_key, code):
    """Создавать проекты может только Организатор.
    PROJECT_CREATE — глобальное действие (require), поэтому чужих 404 нет,
    всем не-организаторам 403."""
    r = await (await client_for(user_key)).post(
        f"{API}/projects",
        json=_valid_payload(world, name="X"),
    )
    assert r.status_code == code


@pytest.mark.parametrize("payload", [
    {"name": "", "start_date": "2027-01-01", "end_date": "2027-06-30"},
    {"name": "    ", "start_date": "2027-01-01", "end_date": "2027-06-30"},
    {"name": "a" * 151, "start_date": "2027-01-01", "end_date": "2027-06-30"},
    {"name": "X", "start_date": "не-дата", "end_date": "2027-06-30"},
    {"name": "X", "start_date": "2027-01-01"},          # нет end_date
    {"start_date": "2027-01-01", "end_date": "2027-06-30"},  # нет name
])
async def test_create_project_validation_is_422(client_for, world, payload):
    r = await (await client_for("organizer")).post(f"{API}/projects", json=payload)
    assert r.status_code == 422


async def test_create_project_end_before_start_is_422_or_400(client_for, world):
    """CHECK end_date >= start_date должен не пустить такой проект.
    FastAPI сам не ловит кросс-полевую валидацию, поэтому ожидаем 400/422
    от БД через обработчик или от валидатора схемы."""
    r = await (await client_for("organizer")).post(
        f"{API}/projects",
        json=_valid_payload(world, start_date="2027-06-30", end_date="2027-01-01"),
    )
    assert r.status_code in (400, 422)


async def test_create_project_curator_not_found_is_404(client_for, world):
    r = await (await client_for("organizer")).post(
        f"{API}/projects",
        json=_valid_payload(world, curator_id=999999),
    )
    assert r.status_code == 404


async def test_create_project_curator_is_not_curator_role(client_for, world):
    """Нельзя назначить куратором студента."""
    r = await (await client_for("organizer")).post(
        f"{API}/projects",
        json=_valid_payload(world, curator_id=world.users["student_a1"].id),
    )
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# GET /api/v1/users/curators — список кураторов
# ═════════════════════════════════════════════════════════════

async def test_curators_list_for_organizer(client_for, world):
    r = await (await client_for("organizer")).get(f"{API}/projects/users/curators")
    assert r.status_code == 200
    ids = {c["id"] for c in r.json()}
    assert ids == {world.users["curator_a"].id, world.users["curator_b"].id}


@pytest.mark.parametrize("user_key", ["curator_a", "student_a1", "admin", "customer"])
async def test_curators_list_only_for_organizer(client_for, user_key):
    r = await (await client_for(user_key)).get(f"{API}/projects/users/curators")
    assert r.status_code == 403


# ═════════════════════════════════════════════════════════════
# GET /projects — список
# ═════════════════════════════════════════════════════════════

async def test_list_organizer_sees_all(client_for, world):
    r = await (await client_for("organizer")).get(f"{API}/projects")
    assert r.status_code == 200
    ids = {p["id"] for p in r.json()}
    assert ids == {world.project_a.id, world.project_b.id}


async def test_list_curator_sees_own_only(client_for, world):
    r = await (await client_for("curator_a")).get(f"{API}/projects")
    assert r.status_code == 200
    ids = {p["id"] for p in r.json()}
    assert ids == {world.project_a.id}


async def test_list_teamlead_sees_own_project(client_for, world):
    r = await (await client_for("teamlead_a1")).get(f"{API}/projects")
    assert r.status_code == 200
    ids = {p["id"] for p in r.json()}
    assert ids == {world.project_a.id}


async def test_list_student_b_sees_project_b(client_for, world):
    r = await (await client_for("student_b1")).get(f"{API}/projects")
    assert r.status_code == 200
    ids = {p["id"] for p in r.json()}
    assert ids == {world.project_b.id}


async def test_list_student_new_sees_nothing(client_for, world):
    """Студент без членства в командах не видит ни одного проекта."""
    r = await (await client_for("student_new")).get(f"{API}/projects")
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.parametrize("user_key", ["admin", "customer"])
async def test_list_admin_and_customer_see_nothing(client_for, user_key):
    r = await (await client_for(user_key)).get(f"{API}/projects")
    assert r.status_code == 200
    assert r.json() == []


# ═════════════════════════════════════════════════════════════
# GET /projects/{id} — карточка
# ═════════════════════════════════════════════════════════════

async def test_get_project_organizer(client_for, world):
    r = await (await client_for("organizer")).get(f"{API}/projects/{world.project_a.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == world.project_a.id
    assert body["name"] == "A"


async def test_get_project_curator_of_own(client_for, world):
    r = await (await client_for("curator_a")).get(f"{API}/projects/{world.project_a.id}")
    assert r.status_code == 200


async def test_get_project_student_of_own(client_for, world):
    r = await (await client_for("student_a1")).get(f"{API}/projects/{world.project_a.id}")
    assert r.status_code == 200


@pytest.mark.parametrize("user_key", ["curator_b", "student_b1", "admin", "customer", "student_new"])
async def test_get_project_foreign_is_404(client_for, world, user_key):
    """Чужой проект — 404, не 403 (не раскрываем существование)."""
    r = await (await client_for(user_key)).get(f"{API}/projects/{world.project_a.id}")
    assert r.status_code == 404


async def test_get_project_unknown_id_is_404(client_for):
    r = await (await client_for("organizer")).get(f"{API}/projects/999999")
    assert r.status_code == 404

@pytest.mark.parametrize("user_key,role", [
    ("organizer", "organizer"), ("curator_a", "curator"),
    ("teamlead_a1", "teamlead"), ("student_a1", "student"),
])
async def test_get_project_returns_my_role(client_for, world, user_key, role):
    r = await (await client_for(user_key)).get(f"{API}/projects/{world.project_a.id}")
    assert r.status_code == 200
    assert r.json()["my_role"] == role


# ═════════════════════════════════════════════════════════════
# PATCH /projects/{id} — редактирование
# ═════════════════════════════════════════════════════════════

async def test_organizer_patches_project(client_for, world, db):
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"name": "Переименованный", "goal": "Новая цель"},
    )
    assert r.status_code == 200
    assert r.json()["name"] == "Переименованный"
    assert r.json()["goal"] == "Новая цель"

    stored = await db.get(Project, world.project_a.id)
    assert stored.name == "Переименованный"


async def test_organizer_can_change_curator(client_for, world):
    """Организатор может назначить/снять куратора."""
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"curator_id": world.users["curator_b"].id},
    )
    assert r.status_code == 200
    assert r.json()["curator_id"] == world.users["curator_b"].id

    # Снять куратора
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"curator_id": None},
    )
    assert r.status_code == 200
    assert r.json()["curator_id"] is None


@pytest.mark.parametrize("user_key,code", [
    ("curator_a", 403),   # видит проект A, но не может менять
    ("teamlead_a1", 403), # видит проект A, но не может менять
    ("student_a1", 403),  # видит проект A, но не может менять
    ("curator_b", 404),   # не видит проект A
    ("student_b1", 404),  # не видит проект A
    ("admin", 404),       # не видит проекты вообще
    ("customer", 404),    # не видит проекты вообще
])
async def test_patch_project_permissions(client_for, world, user_key, code):
    r = await (await client_for(user_key)).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"name": "Z"},
    )
    assert r.status_code == code


async def test_patch_empty_body_is_422(client_for, world):
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={},
    )
    assert r.status_code == 422


async def test_patch_end_before_start_is_rejected(client_for, world):
    """Нельзя сделать так, чтобы end_date < start_date."""
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"end_date": "2025-01-01"},  # start_date у world.project_a = 2026-09-01
    )
    assert r.status_code in (400, 409, 422)


async def test_patch_curator_not_found_is_404(client_for, world):
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"curator_id": 999999},
    )
    assert r.status_code == 404


async def test_patch_curator_wrong_role_is_404(client_for, world):
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/{world.project_a.id}",
        json={"curator_id": world.users["student_a1"].id},
    )
    assert r.status_code == 404


async def test_patch_unknown_project_is_404(client_for):
    r = await (await client_for("organizer")).patch(
        f"{API}/projects/999999",
        json={"name": "Z"},
    )
    assert r.status_code == 404


# ═════════════════════════════════════════════════════════════
# Видимость после создания нового проекта
# ═════════════════════════════════════════════════════════════

async def test_new_project_visible_to_assigned_curator(client_for, world):
    """Сразу после создания куратор, назначенный в payload, видит проект."""
    c = await client_for("organizer")
    r = await c.post(
        f"{API}/projects",
        json=_valid_payload(world, name="Fresh", curator_id=world.users["curator_b"].id),
    )
    assert r.status_code == 201
    new_id = r.json()["id"]

    r2 = await (await client_for("curator_b")).get(f"{API}/projects/{new_id}")
    assert r2.status_code == 200

    # curator_a не видит чужой
    r3 = await (await client_for("curator_a")).get(f"{API}/projects/{new_id}")
    assert r3.status_code == 404