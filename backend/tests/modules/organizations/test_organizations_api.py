"""API-тесты модуля organizations (задача №15).

Справочник организаций ведёт Администратор: он создаёт организации (organization:create).
Список публичный: нужен для выпадающего списка при регистрации по приглашению без токена.
"""

import pytest

pytestmark = pytest.mark.asyncio

API = "/api/v1"  # согласуйте с префиксом, под которым подключён роутер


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
    """Публичный GET работает для любой роли (и без токена, см. выше)."""
    r = await (await client_for(user_key)).get(f"{API}/organizations")
    assert r.status_code == 200


# ═════════════════════════════════════════════════════════════
# POST /organizations — создание (только Администратор)
# ═════════════════════════════════════════════════════════════

async def test_admin_creates_organization(client_for, world):
    """Администратор создаёт организацию: 201 и все переданные поля в ответе."""
    r = await (await client_for("admin")).post(
        f"{API}/organizations",
        json={"name": "Новая организация", "address": "ул. Ленина, 1"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Новая организация"
    assert body["address"] == "ул. Ленина, 1"
    assert body["id"] is not None


async def test_created_organization_appears_in_public_list(client_for, client, world):
    admin = await client_for("admin")
    await admin.post(f"{API}/organizations", json={"name": "Видна в списке"})
    r = await admin.get(f"{API}/organizations")
    assert "Видна в списке" in [o["name"] for o in r.json()]


async def test_admin_creates_minimal(client_for, world):
    """Достаточно только name: остальные поля опциональны."""
    r = await (await client_for("admin")).post(
        f"{API}/organizations", json={"name": "Минимальная"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "Минимальная"
    assert body["address"] is None
    assert body["phone"] is None
    assert body["email"] is None


@pytest.mark.parametrize("user_key", [
    "organizer", "curator_a", "teamlead_a1", "student_a1", "customer",
])
async def test_only_admin_can_create(client_for, world, user_key):
    """Создавать может только Администратор. Остальные, включая Заказчика и Организатора, получают 403."""
    r = await (await client_for(user_key)).post(
        f"{API}/organizations", json={"name": "X"}
    )
    assert r.status_code == 403


async def test_denied_create_does_not_create_anything(client_for, world):
    await (await client_for("customer")).post(f"{API}/organizations", json={"name": "Не должна появиться"})
    r = await (await client_for("admin")).get(f"{API}/organizations")
    assert "Не должна появиться" not in [o["name"] for o in r.json()]


async def test_create_without_token_is_401(client, world):
    """Без токена: 401 (зависимость CurrentUser требует токен)."""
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
    r = await (await client_for("admin")).post(f"{API}/organizations", json=payload)
    assert r.status_code == 422


async def test_create_name_is_stripped(client_for, world):
    """Пробелы по краям убираются."""
    r = await (await client_for("admin")).post(
        f"{API}/organizations", json={"name": "  Космос  "}
    )
    assert r.status_code == 201
    assert r.json()["name"] == "Космос"


# ═════════════════════════════════════════════════════════════
# Уникальность имени
# ═════════════════════════════════════════════════════════════

async def test_duplicate_name_is_409(client_for, world):
    """Имя организации уникально глобально (не в рамках проекта)."""
    c = await client_for("admin")
    r = await c.post(f"{API}/organizations", json={"name": "Дубль"})
    assert r.status_code == 201
    r2 = await c.post(f"{API}/organizations", json={"name": "Дубль"})
    assert r2.status_code == 409
    assert "already taken" in r2.json()["detail"]


async def test_duplicate_name_with_existing_fixture_organization_is_409(client_for, world):
    r = await (await client_for("admin")).post(
        f"{API}/organizations", json={"name": "Тестовая организация"}
    )
    assert r.status_code == 409


async def test_duplicate_name_case_sensitive(client_for, world):
    """В отличие от команд, организации сравниваются чувствительно к регистру
    (уникальность через обычный UNIQUE, не через lower())."""
    c = await client_for("admin")
    r = await c.post(f"{API}/organizations", json={"name": "Reg"})
    assert r.status_code == 201
    r2 = await c.post(f"{API}/organizations", json={"name": "REG"})
    # PostgreSQL UNIQUE чувствителен к регистру: второй пройдёт
    assert r2.status_code == 201