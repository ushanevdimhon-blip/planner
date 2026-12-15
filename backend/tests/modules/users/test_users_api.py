import pytest
from sqlalchemy import select

from app.core.security import verify_password
from app.modules.users.models import User

pytestmark = pytest.mark.asyncio

API = "/api/v1"


def _org_id(world):
    return world.users["admin"].organization_id


def _new_user(world, **over):
    body = {
        "role": "curator", "login": "new_curator", "password": "Str0ngPass!",
        "last_name": "Новиков", "first_name": "Пётр", "middle_name": "Сергеевич",
        "phone": "+79990001122", "email": "new_curator@example.com",
        "organization_id": _org_id(world),
    }
    body.update(over)
    return body


# ======================= №23: профиль =======================

@pytest.mark.parametrize("user_key,code", [
    ("admin", "admin"), ("organizer", "organizer"), ("customer", "customer"),
    ("curator_a", "curator"), ("teamlead_a1", "student"), ("student_a1", "student"),
])
async def test_get_me_returns_profile_and_role(client_for, world, user_key, code):
    r = await (await client_for(user_key)).get(f"{API}/users/me")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == world.users[user_key].id
    assert body["login"] == world.users[user_key].login
    assert body["role"] == code  # учётная роль; тимлид в команде числится «Студентом»
    assert body["organization"]["id"] == _org_id(world)


async def test_get_me_does_not_leak_password(client_for):
    r = await (await client_for("student_a1")).get(f"{API}/users/me")
    text = r.text.lower()
    assert "password" not in text and "hash" not in text


async def test_get_me_without_token_is_401(client):
    assert (await client.get(f"{API}/users/me")).status_code == 401


# ======================= №24: редактирование профиля =======================

async def test_patch_me_updates_allowed_fields(client_for, world):
    r = await (await client_for("student_a1")).patch(f"{API}/users/me", json={
        "last_name": "  Сидоров ", "first_name": "Олег", "phone": "+7 900 000-00-00",
        "email": "oleg@example.com", "organization_id": _org_id(world),
    })
    assert r.status_code == 200
    body = r.json()
    assert (body["last_name"], body["first_name"], body["email"]) == ("Сидоров", "Олег", "oleg@example.com")


async def test_patch_me_can_clear_optional_fields(client_for):
    c = await client_for("student_a1")
    await c.patch(f"{API}/users/me", json={"middle_name": "Иванович", "phone": "+7"})
    r = await c.patch(f"{API}/users/me", json={"middle_name": None, "phone": ""})
    assert (r.json()["middle_name"], r.json()["phone"]) == (None, None)


async def test_patch_me_ignores_login_and_role(client_for, world, db):
    user = world.users["student_a1"]
    login, role_id = user.login, user.role_id
    r = await (await client_for("student_a1")).patch(
        f"{API}/users/me", json={"first_name": "Z", "login": "hacker", "role_id": 1, "role": "admin"})
    assert r.status_code == 200
    assert (r.json()["login"], r.json()["role"]) == (login, "student")
    await db.refresh(user)
    assert (user.login, user.role_id) == (login, role_id)


async def test_patch_me_duplicate_email_is_409_own_email_ok(client_for, world):
    c = await client_for("student_a1")
    other = world.users["student_a2"].email
    assert (await c.patch(f"{API}/users/me", json={"email": other.upper()})).status_code == 409
    own = world.users["student_a1"].email
    assert (await c.patch(f"{API}/users/me", json={"email": own})).status_code == 200


async def test_patch_me_unknown_organization_is_404(client_for):
    r = await (await client_for("student_a1")).patch(f"{API}/users/me", json={"organization_id": 999999})
    assert r.status_code == 404


@pytest.mark.parametrize("payload", [
    {}, {"login": "x"}, {"last_name": None}, {"first_name": ""}, {"email": "not-an-email"},
    {"organization_id": None},
])
async def test_patch_me_validation_is_422(client_for, payload):
    r = await (await client_for("student_a1")).patch(f"{API}/users/me", json=payload)
    assert r.status_code == 422


async def test_patch_me_without_token_is_401(client):
    assert (await client.patch(f"{API}/users/me", json={"first_name": "A"})).status_code == 401


# ======================= №99: администратор создаёт пользователей =======================

@pytest.mark.parametrize("role,role_name", [
    ("organizer", "Организатор"), ("curator", "Куратор"), ("customer", "Заказчик"),
])
async def test_admin_creates_user_with_role(client_for, world, db, role, role_name):
    r = await (await client_for("admin")).post(
        f"{API}/admin/users", json=_new_user(world, role=role))
    assert r.status_code == 201
    body = r.json()
    assert (body["role"], body["role_name"], body["login"]) == (role, role_name, "new_curator")
    assert "password" not in r.text.lower()

    user = await db.scalar(select(User).where(User.login == "new_curator"))
    assert user.hashed_password != "Str0ngPass!"           # только хэш
    assert verify_password("Str0ngPass!", user.hashed_password)


@pytest.mark.parametrize("user_key", ["organizer", "curator_a", "teamlead_a1", "student_a1", "customer"])
async def test_only_admin_can_create_users(client_for, world, user_key):
    r = await (await client_for(user_key)).post(f"{API}/admin/users", json=_new_user(world))
    assert r.status_code == 403


@pytest.mark.parametrize("role", ["admin", "student", "teamlead", ""])
async def test_admin_cannot_create_admin_or_student(client_for, world, role):
    r = await (await client_for("admin")).post(f"{API}/admin/users", json=_new_user(world, role=role))
    assert r.status_code == 422


async def test_admin_create_duplicates_are_409(client_for, world):
    c = await client_for("admin")
    dup_login = await c.post(f"{API}/admin/users", json=_new_user(world, login=world.users["organizer"].login))
    assert dup_login.status_code == 409
    dup_email = await c.post(f"{API}/admin/users", json=_new_user(world, email=world.users["organizer"].email))
    assert dup_email.status_code == 409


@pytest.mark.parametrize("over", [
    {"password": "short"}, {"login": "ab"}, {"email": "bad"}, {"last_name": ""},
])
async def test_admin_create_validation_is_422(client_for, world, over):
    r = await (await client_for("admin")).post(f"{API}/admin/users", json=_new_user(world, **over))
    assert r.status_code == 422


async def test_admin_create_unknown_organization_is_404(client_for, world):
    r = await (await client_for("admin")).post(
        f"{API}/admin/users", json=_new_user(world, organization_id=999999))
    assert r.status_code == 404


# ======================= список кураторов =======================

async def test_organizer_lists_curators(client_for, world):
    r = await (await client_for("organizer")).get(f"{API}/users", params={"role": "curator"})
    assert r.status_code == 200
    ids = {u["id"] for u in r.json()}
    assert ids >= {world.users["curator_a"].id, world.users["curator_b"].id}
    assert world.users["student_a1"].id not in ids
    assert set(r.json()[0]) == {"id", "last_name", "first_name", "middle_name"}  # без email и телефона


@pytest.mark.parametrize("user_key", ["admin", "curator_a", "teamlead_a1", "student_a1", "customer"])
async def test_list_curators_only_for_organizer(client_for, user_key):
    r = await (await client_for(user_key)).get(f"{API}/users", params={"role": "curator"})
    assert r.status_code == 403


@pytest.mark.parametrize("params", [{}, {"role": "student"}, {"role": "admin"}])
async def test_list_users_requires_curator_role_param(client_for, params):
    r = await (await client_for("organizer")).get(f"{API}/users", params=params)
    assert r.status_code == 422
