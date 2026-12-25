import logging

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import Request

from app.core.dependencies import CurrentUser, DbSession
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.users.models import User


logger = logging.getLogger(__name__)

class Role(StrEnum):
    """Эффективная роль в контексте запроса."""
    ADMIN = "admin"
    ORGANIZER = "organizer"
    CUSTOMER = "customer"
    CURATOR = "curator"
    TEAMLEAD = "teamlead"
    STUDENT = "student"


class Action(StrEnum):
    USER_CREATE = "user:create"
    SCHEDULE_VIEW = "schedule:view"
    SCHEDULE_MARK_OWN = "schedule:mark_own"
    PROJECT_CREATE = "project:create"
    PROJECT_DELETE = "project:delete"
    PROJECT_UPDATE = "project:update"
    PROJECT_VIEW = "project:view"
    TEAM_LIST = "team:list"
    TEAM_CREATE = "team:create"
    TEAM_DELETE = "team:delete"
    TEAM_UPDATE_MEMBERS = "team:update_members"
    TEAM_ASSIGN_ROLE = "team:assign_role"
    INVITE_MANAGE = "invite:manage"
    INVITE_ACCEPT = "invite:accept"
    WORKSPACE_ENTER = "team:enter_workspace"
    TASK_WRITE = "task:write"
    TASK_VIEW = "task:view"
    SPRINT_MOVE_TASK = "sprint:move_task"
    SPRINT_CLOSE = "sprint:close"
    SPRINT_CREATE = "sprint:create"
    SPRINT_VIEW   = "sprint:view"
    KANBAN_MOVE = "kanban:move_card"
    KANBAN_CONFIGURE = "kanban:configure"
    PROTOCOL_VIEW = "protocol:view"  # чтение списка и карточки
    PROTOCOL_WRITE = "protocol:write"  # создание, правка, «Создать задачу» из протокола
    SUBTASK_TOGGLE = "subtask:toggle"  # отметка «Выполнено» у подзадачи
    # task:close и task:edit_links проверяются по объекту (assignee_id) в сервисе
    ORGANIZATION_VIEW = "organization:view"
    ORGANIZATION_CREATE = "organization:create"


R = Role
_TEAM = {R.ORGANIZER, R.CURATOR, R.TEAMLEAD, R.STUDENT}

MATRIX: dict[Action, set[Role]] = {
    Action.USER_CREATE: {R.ADMIN},
    Action.SCHEDULE_VIEW: _TEAM | {R.CUSTOMER},
    Action.SCHEDULE_MARK_OWN: _TEAM | {R.CUSTOMER},
    Action.PROJECT_CREATE: {R.ORGANIZER},
    Action.PROJECT_DELETE: {R.ORGANIZER},
    Action.PROJECT_UPDATE: {R.ORGANIZER},
    Action.PROJECT_VIEW: _TEAM,
    Action.TEAM_LIST: {R.ORGANIZER, R.CURATOR},
    Action.TEAM_CREATE: {R.ORGANIZER},
    Action.TEAM_DELETE: {R.ORGANIZER},
    Action.TEAM_UPDATE_MEMBERS: {R.ORGANIZER, R.CURATOR},
    Action.TEAM_ASSIGN_ROLE: {R.ORGANIZER, R.CURATOR},
    Action.INVITE_MANAGE: {R.ORGANIZER},
    Action.INVITE_ACCEPT: {R.STUDENT},
    Action.WORKSPACE_ENTER: _TEAM,
    Action.TASK_WRITE: {R.TEAMLEAD},  # большие задачи, задачи, подзадачи: создание и правка
    Action.TASK_VIEW: _TEAM,
    Action.SPRINT_MOVE_TASK: {R.ORGANIZER, R.CURATOR, R.TEAMLEAD},
    Action.SPRINT_CLOSE: {R.CURATOR, R.TEAMLEAD},
    Action.SPRINT_CREATE: {R.TEAMLEAD, R.CURATOR, R.ORGANIZER},
    Action.SPRINT_VIEW: _TEAM,
    Action.KANBAN_MOVE: {R.TEAMLEAD, R.STUDENT},
    Action.KANBAN_CONFIGURE: {R.CURATOR, R.TEAMLEAD},
    Action.PROTOCOL_VIEW: _TEAM,  # все участники команды: Организатор, Куратор, Тимлид, Студент
    Action.PROTOCOL_WRITE: {R.TEAMLEAD},
    Action.SUBTASK_TOGGLE: _TEAM,
    Action.ORGANIZATION_CREATE: {R.ADMIN},
    Action.ORGANIZATION_VIEW: {R.ADMIN, R.ORGANIZER, R.CUSTOMER, R.CURATOR, R.TEAMLEAD, R.STUDENT},
}

# Действия без контекста объекта: проверяются только по учётной роли.
GLOBAL_ACTIONS = {
    Action.USER_CREATE, Action.PROJECT_CREATE,
    Action.PROJECT_UPDATE, Action.TEAM_CREATE, Action.INVITE_MANAGE,
    Action.INVITE_ACCEPT, Action.SCHEDULE_VIEW, Action.SCHEDULE_MARK_OWN,
    Action.ORGANIZATION_VIEW, Action.ORGANIZATION_CREATE,
    Action.PROTOCOL_WRITE,
}


ROLE_BY_NAME: dict[str, Role] = {
    "Администратор": Role.ADMIN,
    "Организатор": Role.ORGANIZER,
    "Заказчик": Role.CUSTOMER,
    "Куратор": Role.CURATOR,
    "Студент": Role.STUDENT,
}


def account_role(user: User) -> Role:
    """Учётная роль из справочника РОЛЬ. Требует загруженного user.role."""
    return ROLE_BY_NAME[user.role.name]


@dataclass(frozen=True)
class CurrentContext:
    user: User
    role: Role
    team_id: int | None = None
    project_id: int | None = None


def can(role: Role, action: Action) -> bool:
    return role in MATRIX[action]


def require(action: Action) -> Callable[..., Awaitable[User]]:
    """Для действий без контекста объекта: проверка по учётной роли."""
    assert action in GLOBAL_ACTIONS, f"{action} требует контекста, см. require_in"

    async def dep(user: CurrentUser) -> User:
        role = account_role(user)
        if not can(role, action):
            logger.warning("permission denied: user_id=%s role=%s action=%s", user.id, role, action)
            raise PermissionDeniedError()
        return user

    return dep


async def get_effective_role(
    db: AsyncSession, user: User, *, project_id: int | None = None, team_id: int | None = None
) -> Role | None:
    """None означает «объекта для этого пользователя не существует» (отдаём 404)."""
    account = account_role(user)

    # Администратор к проектам и командам доступа не имеет
    if account in (Role.ADMIN, Role.CUSTOMER):
        return None

    if team_id is not None:
        project_id = await db.scalar(select(Team.project_id).where(Team.id == team_id))
        if project_id is None:
            return None  # команды нет

    if project_id is not None:
        found = await db.scalar(select(Project.id).where(Project.id == project_id))
        if found is None:
            return None

    if account is Role.ORGANIZER:
        return Role.ORGANIZER

    # Куратор: по проекту
    if project_id is not None:
        is_curator = await db.scalar(
            select(Project.id).where(Project.id == project_id, Project.curator_id == user.id)
        )
        if is_curator:
            return Role.CURATOR

    # Тимлид/Студент: по участию в команде
    q = select(TeamMember.role).where(TeamMember.user_id == user.id)
    if team_id is not None:
        q = q.where(TeamMember.team_id == team_id)
    else:
        q = q.where(TeamMember.project_id == project_id)
    member_role = await db.scalar(q)
    return Role(member_role) if member_role else None


def require_in(action: Action, *, team_param: str | None = None, project_param: str | None = None):
    """Зависимость для маршрутов вида /teams/{team_id}/...; id берётся из path."""
    assert team_param or project_param, "нужен хотя бы один параметр контекста"

    async def dep(request: Request, user: CurrentUser, db: DbSession) -> CurrentContext:
        ctx: dict[str, int] = {}
        try:
            if team_param:
                ctx["team_id"] = int(request.path_params[team_param])
            if project_param:
                ctx["project_id"] = int(request.path_params[project_param])
        except (KeyError, ValueError) as e:
            logger.warning("bad path param: user_id=%s action=%s", user.id, action)
            raise NotFoundError()
        role = await get_effective_role(db, user, **ctx)
        if role is None:
            logger.info("object hidden: user_id=%s account_role=%s action=%s ctx=%s",user.id, account_role(user), action, ctx)
            raise NotFoundError()          # нет доступа к объекту → 404
        if not can(role, action):
            logger.warning("permission denied: user_id=%s role=%s action=%s", user.id, role, action)
            raise PermissionDeniedError()  # объект виден, но действие запрещено → 403
        return CurrentContext(user=user, role=role, **ctx)

    return dep