from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import Role, account_role
from app.core.visibility import visible_teams
from app.modules.tasks.models import Task, TaskStatus
from app.modules.teams.models import Team, TeamMember
from app.modules.teams.schemas import (
    MemberOut, TeamCreate, TeamDetailOut, TeamOut, TeamUpdate,
)
from app.modules.users.models import User

from app.core import events
from app.core.events import MemberAdded, MemberRemoved, RoleChanged

NAME_TAKEN = "team name is already taken in this project"
NO_SEATS = "no free seats in the team"


class MemberHasOpenTasksError(ConflictError):
    """409 со списком незавершённых задач: detail = {"message": ..., "tasks": [{id, name}]}."""


def _out(team: Team, count: int) -> TeamOut:
    return TeamOut(
        id=team.id, project_id=team.project_id, name=team.name,
        member_limit=team.member_limit, members_count=count,
        free_seats=max(team.member_limit - count, 0),
    )


def _member_out(user: User, role: str) -> MemberOut:
    return MemberOut(user_id=user.id, role=role, last_name=user.last_name,
                     first_name=user.first_name, middle_name=user.middle_name)


async def _lock_team(db: AsyncSession, team_id: int) -> Team:
    """Блокировка строки команды: правка лимита, добавление, удаление и принятие
    приглашения выстраиваются в очередь, лимит не превысить гонкой."""
    team = await db.scalar(
        select(Team).where(Team.id == team_id).with_for_update()
        .execution_options(populate_existing=True)
    )
    if team is None:
        raise NotFoundError("team not found")
    return team


async def _counts(db: AsyncSession, team_ids: list[int]) -> dict[int, int]:
    if not team_ids:
        return {}
    rows = await db.execute(
        select(TeamMember.team_id, func.count())
        .where(TeamMember.team_id.in_(team_ids))
        .group_by(TeamMember.team_id)
    )
    return dict(rows.all())


async def _name_taken(db: AsyncSession, project_id: int, name: str,
                      exclude_id: int | None = None) -> bool:
    q = select(Team.id).where(Team.project_id == project_id,
                              func.lower(Team.name) == name.lower())
    if exclude_id is not None:
        q = q.where(Team.id != exclude_id)
    return await db.scalar(q.limit(1)) is not None


async def create_team(db: AsyncSession, project_id: int, data: TeamCreate) -> TeamOut:
    if await _name_taken(db, project_id, data.name):
        raise ConflictError(NAME_TAKEN)
    team = Team(project_id=project_id, name=data.name, member_limit=data.member_limit)
    try:
        async with db.begin_nested():
            db.add(team)
            await db.flush()
    except IntegrityError:  # гонка: сработал UNIQUE (project_id, name)
        raise ConflictError(NAME_TAKEN)
    return _out(team, 0)


async def list_teams(db: AsyncSession, user, project_id: int) -> list[TeamOut]:
    teams = (await db.scalars(
        visible_teams(user).where(Team.project_id == project_id).order_by(Team.name)
    )).all()
    counts = await _counts(db, [t.id for t in teams])
    return [_out(t, counts.get(t.id, 0)) for t in teams]


async def get_team(db: AsyncSession, user, team_id: int) -> TeamDetailOut:
    team = await db.scalar(visible_teams(user).where(Team.id == team_id))
    if team is None:
        raise NotFoundError("team not found")
    rows = await db.execute(
        select(User, TeamMember.role)
        .join(TeamMember, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id)
        .order_by(TeamMember.role.desc(), User.last_name, User.first_name)  # тимлид первым
    )
    members = [_member_out(u, role) for u, role in rows.all()]
    return TeamDetailOut(**_out(team, len(members)).model_dump(), members=members)


async def update_team(db: AsyncSession, team_id: int, data: TeamUpdate) -> TeamOut:
    team = await _lock_team(db, team_id)
    count = (await _counts(db, [team_id])).get(team_id, 0)

    if data.member_limit is not None and data.member_limit < count:
        raise ConflictError(f"member limit cannot be lower than current members count ({count})")
    if data.name is not None and data.name != team.name:
        if await _name_taken(db, team.project_id, data.name, exclude_id=team_id):
            raise ConflictError(NAME_TAKEN)
        team.name = data.name
    if data.member_limit is not None:
        team.member_limit = data.member_limit
    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError:
        raise ConflictError(NAME_TAKEN)
    return _out(team, count)


async def add_member(db: AsyncSession, team_id: int, user_id: int, actor_id: int) -> MemberOut:
    team = await _lock_team(db, team_id)
    user = await db.get(User, user_id, options=[selectinload(User.role)])
    if user is None:
        raise NotFoundError("user not found")
    if account_role(user) is not Role.STUDENT:
        raise ConflictError("only users with the student role can be added to a team")

    existing = await db.scalar(
        select(TeamMember.team_id)
        .where(TeamMember.project_id == team.project_id, TeamMember.user_id == user_id)
    )
    if existing == team_id:
        raise ConflictError("user is already a member of this team")
    if existing is not None:
        raise ConflictError("user is already a member of a team in this project")

    count = (await _counts(db, [team_id])).get(team_id, 0)
    if count >= team.member_limit:
        raise ConflictError(NO_SEATS)

    try:
        async with db.begin_nested():
            db.add(TeamMember(user_id=user_id, team_id=team_id,
                              project_id=team.project_id, role="student"))
            await db.flush()
    except IntegrityError:  # uq_team_members_project_user: параллельное добавление
        raise ConflictError("user is already a member of a team in this project")
    await events.publish(db, MemberAdded(
        team_id=team_id, team_name=team.name, user_id=user_id, actor_id=actor_id))
    return _member_out(user, "student")


async def _open_tasks(db: AsyncSession, team_id: int, user_id: int) -> list[dict]:
    """Незавершённые задачи участника в этой команде (он исполнитель)."""
    rows = await db.execute(
        select(Task.id, Task.name)
        .where(Task.team_id == team_id,
               Task.assignee_id == user_id,
               Task.status != TaskStatus.DONE)
        .order_by(Task.id)
    )
    return [{"id": r.id, "name": r.name} for r in rows]


async def remove_member(db: AsyncSession, team_id: int, user_id: int, actor_id: int) -> None:
    team = await _lock_team(db, team_id)
    is_member = await db.scalar(
        select(func.count()).select_from(TeamMember)
        .where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    if not is_member:
        raise NotFoundError("member not found")
    tasks = await _open_tasks(db, team_id, user_id)
    if tasks:
        raise MemberHasOpenTasksError(
            {"message": "member has unfinished tasks", "tasks": tasks}
        )
    await db.execute(
        delete(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )
    await events.publish(db, MemberRemoved(
        team_id=team_id, team_name=team.name, user_id=user_id, actor_id=actor_id))


async def set_member_role(db: AsyncSession, team_id: int, user_id: int, role: str, actor_id: int) -> MemberOut:
    team = await _lock_team(db, team_id)
    row = (await db.execute(
        select(User, TeamMember)
        .join(TeamMember, TeamMember.user_id == User.id)
        .where(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
    )).first()
    if row is None:
        raise NotFoundError("member not found")
    user, member = row
    old_role = member.role
    member.role = role
    await db.flush()
    if role != old_role:
        await events.publish(db, RoleChanged(
            team_id=team_id, team_name=team.name, user_id=user_id,
            new_role=role, actor_id=actor_id))
    return _member_out(user, role)
