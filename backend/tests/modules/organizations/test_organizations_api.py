"""API-тесты модуля organizations (задача №15)."""

import pytest

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ═════════════════════════════════════════════════════════════
# GET /organizations — публичный список
# ═════════════════════════════════════════════════════════════

async def test_list_organizations_public(client, world):
    """GET доступен без авторизации (зависимости CurrentUser нет)."""
    r = await client.get(f"{API}/organizations")
    assert r.status_code == 200
    names = [o["name"] for o in r.json()]
    assert "Тестовая организация" in names  # из фикстуры world


async def test_list_organizations_sorted(client, world):
    """Список отсортирован по имени."""
    r = await client.get(f"{API}/organizations")
    names = [o["name"] for o in r.json()]
    assert names == sorted(names)


@pytest.mark.parametrize("user_key", [
    "organizer", "curator_a", "teamlead_a1", "student_a1", "admin", "customer",
])
async def test_list_works_for_any_role(client_for, user_key, world):
    """Публичный GET работает для любой роли и без токена."""
    r = await (await client_for(user_key)).get(f"{API}/organizations")
    assert r.status_code == 200


# ═════════════════════════════════════════════════════════════
# POST /organizations — создание (только Заказчик)
# ═════════════════════════════════════════════════════════════

async def test_customer_creates_organization(client_for, world, db):
    """Заказчик создаёт организацию — 201, запись в БД."""
    r = await (await client_for("customer")).post(
        f"{API}/organizations",
        json={"name": "Новая организация", "address": "ул. Ленина, 1"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Новая организация"
    assert body["address"] == "ул. Ленина, 1"
    assert body["id"] is not None


async def test_customer_creates_minimal(client_for, world):
    """Достаточно только name — остальные поля опциональны."""
    r = await (await client_for("customer")).post(
        f"{API}/organizations", json={"name": "Минимальная"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Минимальная"
    assert body["address"] is None
    assert body["phone"] is None
    assert body["email"] is None


@pytest.mark.parametrize("user_key,code", [
    ("organizer", 403),
    ("curator_a", 403),
    ("teamlead_a1", 403),
    ("student_a1", 403),
    ("admin", 403),
])
async def test_create_permissions(client_for, world, user_key, code):
    """Создавать может только Заказчик. Остальные — 403."""
    r = await (await client_for(user_key)).post(
        f"{API}/organizations", json={"name": "X"}
    )
    assert r.status_code == code


async def test_create_without_token_is_401(client, world):
    """Без токена — 401 (зависимость CurrentUser требует токен)."""
    r = await client.post(f"{API}/organizations", json={"name": "X"})
    assert r.status_code == 401


# ═════════════════════════════════════════════════════════════
# Валидация
# ═════════════════════════════════════════════════════════════

@pytest.mark.parametrize("payload", [
    {"name": ""},
    {"name": "    "},
    {"name": "a" * 201},
    {"name": "X", "address": "b" * 256},
    {"name": "X", "phone": "1" * 21},
    {"name": "X", "email": "not-an-email"},
    {},  # name обязателен
])
async def test_create_validation_is_422(client_for, world, payload):
    r = await (await client_for("customer")).post(
        f"{API}/organizations", json=payload
    )
    assert r.status_code == 422


async def test_create_name_is_stripped(client_for, world, db):
    """Пробелы по краям убираются."""
    r = await (await client_for("customer")).post(
        f"{API}/organizations", json={"name": "  Космос  "}
    )
    assert r.status_code == 201
    assert r.json()["name"] == "Космос"


# ═════════════════════════════════════════════════════════════
# Уникальность имени
# ═════════════════════════════════════════════════════════════

async def test_duplicate_name_is_409(client_for, world):
    """Имя организации уникально глобально (не в рамках проекта)."""
    c = await client_for("customer")
    r = await c.post(f"{API}/organizations", json={"name": "Дубль"})
    assert r.status_code == 201
    r2 = await c.post(f"{API}/organizations", json={"name": "Дубль"})
    assert r2.status_code == 409
    assert "already taken" in r2.json()["detail"]


async def test_duplicate_name_case_sensitive(client_for, world):
    """В отличие от команд, организации сравниваются чувствительно к регистру
    (уникальность через обычный UNIQUE, не через lower())."""
    c = await client_for("customer")
    r = await c.post(f"{API}/organizations", json={"name": "Reg"})
    assert r.status_code == 201
    r2 = await c.post(f"{API}/organizations", json={"name": "REG"})
    # PostgreSQL UNIQUE чувствителен к регистру → второй пройдёт
    assert r2.status_code == 201


async def test_empty_string_after_strip_is_422(client_for, world):
    """name='   ' → strip → '' → ошибка."""
    r = await (await client_for("customer")).post(
        f"{API}/organizations", json={"name": "     "}
    )
    assert r.status_code == 422