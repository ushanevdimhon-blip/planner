import secrets
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, GoneError, NotFoundError
from app.core.permissions import ROLE_BY_NAME, Role
from app.core.security import create_jwt_token, hash_password
from app.modules.invitations.models import Invitation
from app.modules.invitations.schemas import InviteRegisterIn, InviteState
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import Organization, Role as RoleRow, User

from app.core import events
from app.core.events import MemberAdded


logger = logging.getLogger(__name__)

INVITE_TTL = timedelta(days=7)
STUDENT_ROLE_NAME = next(name for name, role in ROLE_BY_NAME.items() if role is Role.STUDENT)


def utcnow() -> datetime:
    """В БД хранится naive UTC (как в datetime.utcnow в моделях)."""
    return datetime.now(UTC).replace(tzinfo=None)


async def _lock_team(db: AsyncSession, team_id: int) -> Team:
    """Блокирует строку команды: выпуск, перевыпуск и принятие выстраиваются в очередь."""
    team = await db.scalar(
        select(Team).where(Team.id == team_id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if team is None:
        logger.error("team not found: %s", team_id)
        raise NotFoundError("team not found")
    return team


async def _members_count(db: AsyncSession, team_id: int) -> int:
    count = await db.scalar(
        select(func.count()).select_from(TeamMember).where(TeamMember.team_id == team_id)
    )
    return count or 0


async def _revoke_open(db: AsyncSession, team_id: int, now: datetime) -> None:
    """Отзывает все неотозванные ссылки команды (в том числе просроченные)."""
    await db.execute(
        update(Invitation)
        .where(Invitation.team_id == team_id, Invitation.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def _new_invitation(team_id: int, now: datetime) -> Invitation:
    logger.debug("new invitation for team %s", team_id)
    return Invitation(
        team_id=team_id,
        token=secrets.token_urlsafe(32),
        created_at=now,
        expires_at=now + INVITE_TTL,
    )


async def get_or_issue(db: AsyncSession, team_id: int) -> tuple[Team, Invitation, int]:
    """Текущая действующая ссылка команды; если её нет или она истекла, выпускает новую."""
    team = await _lock_team(db, team_id)
    now = utcnow()
    invite = await db.scalar(
        select(Invitation).where(Invitation.team_id == team_id, Invitation.revoked_at.is_(None))
    )
    if invite is None or invite.expires_at <= now:
        await _revoke_open(db, team_id, now)  # истёкшую закрываем, иначе она мешает индексу
        invite = _new_invitation(team_id, now)
        db.add(invite)
        await db.flush()
    return team, invite, await _members_count(db, team_id)


async def reissue(db: AsyncSession, team_id: int) -> tuple[Team, Invitation, int]:
    """Отзывает прежнюю ссылку (даже действующую) и выпускает новую."""
    team = await _lock_team(db, team_id)
    now = utcnow()
    await _revoke_open(db, team_id, now)
    invite = _new_invitation(team_id, now)
    db.add(invite)
    await db.flush()
    logger.debug("link reissue for team %s", team_id)
    return team, invite, await _members_count(db, team_id)


@dataclass
class InviteInfo:
    invite: Invitation
    team: Team
    project: Project
    members_count: int
    state: InviteState


def _state(invite: Invitation, team: Team, members_count: int, now: datetime) -> InviteState:
    if invite.revoked_at is not None:
        return InviteState.REVOKED
    if invite.expires_at <= now:
        return InviteState.EXPIRED
    if members_count >= team.member_limit:
        return InviteState.FULL
    return InviteState.ACTIVE


async def inspect_invite(db: AsyncSession, token: str) -> InviteInfo:
    """Находит ссылку по токену и определяет её состояние. Неизвестный токен: 404."""
    row = (await db.execute(
        select(Invitation, Team, Project)
        .join(Team, Team.id == Invitation.team_id)
        .join(Project, Project.id == Team.project_id)
        .where(Invitation.token == token)
        .execution_options(populate_existing=True)
    )).first()
    if row is None:
        logger.error("invalid invite token: %s", token)
        raise NotFoundError("invitation not found")
    invite, team, project = row
    count = await _members_count(db, team.id)
    return InviteInfo(invite, team, project, count, _state(invite, team, count, utcnow()))


async def curator_name(db: AsyncSession, project: Project) -> str | None:
    if project.curator_id is None:
        return None
    curator = await db.get(User, project.curator_id)
    return f"{curator.last_name} {curator.first_name}" if curator else None


def ensure_joinable(state: InviteState) -> None:
    """Ссылка недействительна: 410; мест нет: 409."""
    if state in (InviteState.EXPIRED, InviteState.REVOKED):
        raise GoneError("invitation link is no longer valid")
    if state is InviteState.FULL:
        raise ConflictError("no free seats in the team")


async def register_student(db: AsyncSession, token: str, data: InviteRegisterIn) -> str:
    """Создаёт Студента без команды и возвращает access-токен. В команду не добавляет."""
    info = await inspect_invite(db, token)
    ensure_joinable(info.state)

    taken = await db.scalar(
        select(User.id).where((User.login == data.login) | (User.email == data.email))
    )
    if taken is not None:
        logger.error("invalid invite token: %s", token)
        raise ConflictError("login or email is already taken")
    if await db.get(Organization, data.organization_id) is None:
        logger.error("invalid organization id: %s", data.organization_id)
        raise NotFoundError("organization not found")
    role = await db.scalar(select(RoleRow).where(RoleRow.name == STUDENT_ROLE_NAME))
    if role is None:
        logger.error(f"role {STUDENT_ROLE_NAME!r} is not seeded")
        raise RuntimeError(f"role {STUDENT_ROLE_NAME!r} is not seeded")

    user = User(
        last_name=data.last_name, first_name=data.first_name, middle_name=data.middle_name,
        phone=data.phone, email=data.email, login=data.login,
        hashed_password=hash_password(data.password),
        role_id=role.id, organization_id=data.organization_id,
    )
    try:
        async with db.begin_nested():
            db.add(user)
    except IntegrityError:  # гонка за один и тот же логин или email
        logger.error("duplicate invite token: %s", token)
        raise ConflictError("login or email is already taken")
    return create_jwt_token(user.id)


async def accept_invite(db: AsyncSession, token: str, user: User) -> TeamMember:
    """Добавляет пользователя в команду одной транзакцией с блокировкой команды."""
    # 1. найти команду по токену (без блокировки)
    team_id = await db.scalar(select(Invitation.team_id).where(Invitation.token == token))
    if team_id is None:
        raise NotFoundError("invitation not found")

    # 2. заблокировать команду и перечитать всё уже под блокировкой:
    #    перевыпуск и параллельные принятия ждут здесь, поэтому видим актуальное состояние
    team = await _lock_team(db, team_id)
    info = await inspect_invite(db, token)
    ensure_joinable(info.state)

    # 3. пользователь не должен уже состоять в команде этого проекта
    already = await db.scalar(
        select(TeamMember.id).where(
            TeamMember.project_id == team.project_id, TeamMember.user_id == user.id
        )
    )
    if already is not None:
        logger.error("user is already a member of a team in this project, token: %s", token)
        raise ConflictError("user is already a member of a team in this project")

    member = TeamMember(
        user_id=user.id, team_id=team.id, project_id=team.project_id, role="student"
    )
    try:
        async with db.begin_nested():
            db.add(member)
    except IntegrityError:  # тот же пользователь одновременно принял ссылки двух команд проекта
        logger.error("duplicate invite token: %s", token)
        raise ConflictError("user is already a member of a team in this project")
    await events.publish(db, MemberAdded(team_id=team_id, user_id=user.id, team_name=team.name, actor_id=user.id))
    return member
