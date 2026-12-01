from datetime import datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.modules.invitations.models import Invitation
from app.modules.invitations.service import utcnow

pytestmark = pytest.mark.asyncio

API = "/api/v1"


async def _all(db, team_id):
    rows = await db.execute(
        select(Invitation).where(Invitation.team_id == team_id).order_by(Invitation.id)
    )
    return rows.scalars().all()


def _unrevoked(invites):
    return [i for i in invites if i.revoked_at is None]


# ---------- выпуск и получение ----------

async def test_get_issues_link_for_7_days_with_seats(client_for, world):
    resp = await (await client_for("organizer")).get(f"{API}/teams/{world.team_a1.id}/invite")
    assert resp.status_code == 200
    body = resp.json()
    assert body["path"] == f"/invite/{body['token']}"
    ttl = datetime.fromisoformat(body["expires_at"]) - datetime.fromisoformat(body["created_at"])
    assert ttl == timedelta(days=7)
    # в команде A1 два участника (тимлид и студент), лимит 5
    assert (body["member_limit"], body["members_count"], body["free_seats"]) == (5, 2, 3)


async def test_get_is_idempotent(client_for, world, db):
    client = await client_for("organizer")
    url = f"{API}/teams/{world.team_a1.id}/invite"
    first = (await client.get(url)).json()
    second = (await client.get(url)).json()
    assert first["token"] == second["token"]
    assert len(await _all(db, world.team_a1.id)) == 1


async def test_free_seats_not_negative_when_full(client_for, world, db):
    world.team_a1.member_limit = 2
    await db.flush()
    body = (await (await client_for("organizer")).get(f"{API}/teams/{world.team_a1.id}/invite")).json()
    assert body["free_seats"] == 0


async def test_expired_link_is_replaced(client_for, world, db):
    client = await client_for("organizer")
    url = f"{API}/teams/{world.team_a1.id}/invite"
    old = (await client.get(url)).json()
    (invite,) = await _all(db, world.team_a1.id)
    invite.expires_at = utcnow() - timedelta(minutes=1)
    await db.flush()

    new = (await client.get(url)).json()
    assert new["token"] != old["token"]
    invites = await _all(db, world.team_a1.id)
    assert len(_unrevoked(invites)) == 1
    assert invites[0].revoked_at is not None  # просроченная закрыта, индекс не нарушен


# ---------- перевыпуск ----------

async def test_reissue_revokes_active_link(client_for, world, db):
    """Регрессия: старый CHECK не давал отозвать ссылку, у которой срок ещё не истёк."""
    client = await client_for("organizer")
    old = (await client.get(f"{API}/teams/{world.team_a1.id}/invite")).json()

    resp = await client.post(f"{API}/teams/{world.team_a1.id}/invite/reissue")
    assert resp.status_code == 201
    new = resp.json()
    assert new["token"] != old["token"]

    invites = await _all(db, world.team_a1.id)
    assert len(invites) == 2
    assert [i.token for i in _unrevoked(invites)] == [new["token"]]
    assert invites[0].revoked_at is not None


async def test_reissue_without_existing_link(client_for, world, db):
    resp = await (await client_for("organizer")).post(
        f"{API}/teams/{world.team_a1.id}/invite/reissue"
    )
    assert resp.status_code == 201
    assert len(_unrevoked(await _all(db, world.team_a1.id))) == 1


async def test_reissue_does_not_touch_other_teams(client_for, world, db):
    client = await client_for("organizer")
    other = (await client.get(f"{API}/teams/{world.team_a2.id}/invite")).json()
    await client.post(f"{API}/teams/{world.team_a1.id}/invite/reissue")
    (still,) = _unrevoked(await _all(db, world.team_a2.id))
    assert still.token == other["token"]


# ---------- права ----------

@pytest.mark.parametrize("method,suffix", [("get", ""), ("post", "/reissue")])
@pytest.mark.parametrize("user_key,expected", [
    ("organizer", 200),
    ("curator_a", 403),      # Куратор своего проекта: объект виден, права нет
    ("teamlead_a1", 403),
    ("student_a1", 403),
    ("student_a2", 404),     # другая команда того же проекта
    ("curator_b", 404),
    ("student_b1", 404),
    ("admin", 404),
])
async def test_invite_link_permissions(client_for, world, method, suffix, user_key, expected):
    client = await client_for(user_key)
    resp = await getattr(client, method)(f"{API}/teams/{world.team_a1.id}/invite{suffix}")
    ok = 200 if method == "get" else 201
    assert resp.status_code == (ok if expected == 200 else expected)


async def test_unknown_team_is_404_even_for_organizer(client_for):
    resp = await (await client_for("organizer")).get(f"{API}/teams/999999/invite")
    assert resp.status_code == 404


# ---------- ограничения БД ----------

def _invite(team_id, **kw):
    now = utcnow()
    return Invitation(
        team_id=team_id, token=kw.pop("token"), created_at=now,
        expires_at=kw.pop("expires_at", now + timedelta(days=7)), **kw,
    )


async def test_db_allows_only_one_unrevoked_link_per_team(world, db):
    db.add(_invite(world.team_a1.id, token="t1"))
    await db.flush()
    with pytest.raises(IntegrityError):
        async with db.begin_nested():
            db.add(_invite(world.team_a1.id, token="t2"))


async def test_db_allows_revoking_active_link(world, db):
    """Регрессия на удалённый CHECK: отзыв ссылки со сроком в будущем должен проходить."""
    invite = _invite(world.team_a1.id, token="t1")
    db.add(invite)
    await db.flush()
    invite.revoked_at = utcnow()
    await db.flush()


async def test_db_allows_new_link_after_revoke(world, db):
    first = _invite(world.team_a1.id, token="t1")
    db.add(first)
    await db.flush()
    first.revoked_at = utcnow()
    await db.flush()
    db.add(_invite(world.team_a1.id, token="t2"))
    await db.flush()
