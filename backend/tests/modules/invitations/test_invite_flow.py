"""Проверка ссылки (№43), регистрация (№44), принятие (№45)."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.security import verify_jwt_token
from app.modules.invitations import service
from app.modules.teams.models import TeamMember
from app.modules.users.models import Organization, User

pytestmark = pytest.mark.asyncio

API = "/api/v1"


# ---------------------------------------------------------------- помощники

async def _link(db, team) -> str:
    _, invite, _ = await service.get_or_issue(db, team.id)
    return invite.token


async def _expire(db, team):
    _, invite, _ = await service.get_or_issue(db, team.id)
    invite.expires_at = service.utcnow() - timedelta(minutes=1)
    await db.flush()
    return invite.token


async def _revoke(db, team) -> str:
    token = await _link(db, team)
    await service.reissue(db, team.id)
    return token  # старая, уже отозванная ссылка


async def _fill(db, team):
    team.member_limit = 2  # в A1 уже два участника
    await db.flush()


def _register_body(org_id, **over):
    body = {
        "last_name": "Новиков", "first_name": "Артём", "middle_name": None, "phone": None,
        "email": "novikov@example.com", "organization_id": org_id,
        "login": "novikov", "password": "StrongPass123",
    }
    body.update(over)
    return body


async def _org_id(db) -> int:
    return (await db.execute(select(Organization.id))).scalars().first()


async def _users_with_login(db, login) -> int:
    return await db.scalar(select(func.count()).select_from(User).where(User.login == login))


async def _memberships(db, user_id):
    rows = await db.execute(select(TeamMember).where(TeamMember.user_id == user_id))
    return rows.scalars().all()


# ---------------------------------------------------------------- №43: проверка ссылки

async def test_preview_active(client, world, db):
    token = await _link(db, world.team_a1)
    resp = await client.get(f"{API}/invites/{token}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "active"
    assert (body["team_name"], body["project_name"]) == ("A1", "A")
    assert "curator_a" in body["curator_name"]
    assert (body["members_count"], body["member_limit"]) == (2, 5)


async def test_preview_does_not_leak_personal_data(client, world, db):
    token = await _link(db, world.team_a1)
    body = (await client.get(f"{API}/invites/{token}")).json()
    assert set(body) == {
        "state", "team_name", "project_name", "curator_name", "members_count", "member_limit"
    }


async def test_preview_unknown_token_is_404(client, world):
    assert (await client.get(f"{API}/invites/no-such-token")).status_code == 404


@pytest.mark.parametrize("make_token,state", [
    (_expire, "expired"),
    (_revoke, "revoked"),
])
async def test_preview_link_states(client, world, db, make_token, state):
    token = await make_token(db, world.team_a1)
    assert (await client.get(f"{API}/invites/{token}")).json()["state"] == state


async def test_preview_full_team(client, world, db):
    token = await _link(db, world.team_a1)
    await _fill(db, world.team_a1)
    assert (await client.get(f"{API}/invites/{token}")).json()["state"] == "full"


# ---------------------------------------------------------------- №44: регистрация

async def test_register_creates_student_without_team(client, world, db):
    token = await _link(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(await _org_id(db))
    )
    assert resp.status_code == 201
    payload = verify_jwt_token(resp.json()["access_token"])

    user = await db.get(User, int(payload["sub"]))
    assert user.login == "novikov"
    await db.refresh(user, ["role"])
    assert user.role.name == "Студент"
    assert await _memberships(db, user.id) == []  # в команду добавляет только accept


@pytest.mark.parametrize("make_token,expected", [(_expire, 410), (_revoke, 410)])
async def test_register_with_invalid_link_creates_nobody(client, world, db, make_token, expected):
    token = await make_token(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(await _org_id(db))
    )
    assert resp.status_code == expected
    assert await _users_with_login(db, "novikov") == 0


async def test_register_with_full_team_is_409_and_creates_nobody(client, world, db):
    token = await _link(db, world.team_a1)
    await _fill(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(await _org_id(db))
    )
    assert resp.status_code == 409
    assert await _users_with_login(db, "novikov") == 0


async def test_register_unknown_token_is_404(client, world, db):
    resp = await client.post(
        f"{API}/invites/nope/register", json=_register_body(await _org_id(db))
    )
    assert resp.status_code == 404


@pytest.mark.parametrize("over", [
    {"login": "student_a1"},                    # логин занят
    {"email": "student_a1@example.com"},        # email занят
])
async def test_register_duplicate_login_or_email_is_409(client, world, db, over):
    token = await _link(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(await _org_id(db), **over)
    )
    assert resp.status_code == 409


async def test_register_unknown_organization_is_404(client, world, db):
    token = await _link(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(999_999)
    )
    assert resp.status_code == 404


@pytest.mark.parametrize("over", [
    {"password": "short"},
    {"email": "not-an-email"},
    {"login": "ab"},
])
async def test_register_validation_is_422(client, world, db, over):
    token = await _link(db, world.team_a1)
    resp = await client.post(
        f"{API}/invites/{token}/register", json=_register_body(await _org_id(db), **over)
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------- №45: принятие

async def test_accept_adds_student_to_team(client_for, world, db):
    token = await _link(db, world.team_a1)
    user = world.users["student_new"]
    resp = await (await client_for("student_new")).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 200
    assert resp.json() == {
        "team_id": world.team_a1.id, "project_id": world.project_a.id, "role": "student"
    }
    (member,) = await _memberships(db, user.id)
    assert (member.team_id, member.role) == (world.team_a1.id, "student")
    assert await service._members_count(db, world.team_a1.id) == 3


async def test_accept_twice_is_409(client_for, world, db):
    token = await _link(db, world.team_a1)
    client = await client_for("student_new")
    assert (await client.post(f"{API}/invites/{token}/accept")).status_code == 200
    assert (await client.post(f"{API}/invites/{token}/accept")).status_code == 409
    assert len(await _memberships(db, world.users["student_new"].id)) == 1


async def test_accept_when_already_in_other_team_of_project_is_409(client_for, world, db):
    token = await _link(db, world.team_a2)            # student_a1 уже в A1, тот же проект A
    resp = await (await client_for("student_a1")).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 409
    (member,) = await _memberships(db, world.users["student_a1"].id)
    assert member.team_id == world.team_a1.id           # не перенесён


async def test_accept_into_another_project_is_allowed(client_for, world, db):
    token = await _link(db, world.team_b1)            # student_a1 состоит только в проекте A
    resp = await (await client_for("student_a1")).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 200
    assert len(await _memberships(db, world.users["student_a1"].id)) == 2


async def test_accept_full_team_is_409(client_for, world, db):
    token = await _link(db, world.team_a1)
    await _fill(db, world.team_a1)
    resp = await (await client_for("student_new")).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 409
    assert await _memberships(db, world.users["student_new"].id) == []


@pytest.mark.parametrize("make_token", [_expire, _revoke])
async def test_accept_invalid_link_is_410(client_for, world, db, make_token):
    token = await make_token(db, world.team_a1)
    resp = await (await client_for("student_new")).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 410
    assert await _memberships(db, world.users["student_new"].id) == []


async def test_accept_after_reissue_old_link_is_410_new_works(client_for, world, db):
    old = await _revoke(db, world.team_a1)
    new = await _link(db, world.team_a1)
    client = await client_for("student_new")
    assert (await client.post(f"{API}/invites/{old}/accept")).status_code == 410
    assert (await client.post(f"{API}/invites/{new}/accept")).status_code == 200


async def test_accept_unknown_token_is_404(client_for, world):
    resp = await (await client_for("student_new")).post(f"{API}/invites/nope/accept")
    assert resp.status_code == 404


@pytest.mark.parametrize("user_key", ["organizer", "curator_a", "admin"])
async def test_accept_only_for_students(client_for, world, db, user_key):
    token = await _link(db, world.team_a1)
    resp = await (await client_for(user_key)).post(f"{API}/invites/{token}/accept")
    assert resp.status_code == 403


async def test_decline_changes_nothing(client_for, world, db):
    """Отказа на бэкенде нет: пользователь просто не вызывает accept."""
    token = await _link(db, world.team_a1)
    user = world.users["student_new"]
    assert await _memberships(db, user.id) == []
    assert (await (await client_for("student_new")).get(f"{API}/invites/{token}")).json()[
        "members_count"
    ] == 2
