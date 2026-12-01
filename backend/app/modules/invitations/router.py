from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.config import settings
from app.core.dependencies import DbSession
from app.core.permissions import Action, CurrentContext, require_in, require
from app.modules.invitations import service
from app.modules.invitations.models import Invitation
from app.modules.invitations.schemas import InviteLinkOut, AcceptOut, InvitePreviewOut, InviteRegisterIn
from app.modules.auth.schemas import TokenResponse
from app.modules.teams.models import Team
from app.modules.users.models import User

router = APIRouter(tags=["invitations"])

# Управлять ссылкой может только Организатор (invite:manage).
# require_in даёт 404 чужой/несуществующей команде и 403 остальным ролям.
InviteManager = Annotated[
    CurrentContext, Depends(require_in(Action.INVITE_MANAGE, team_param="team_id"))
]


def _to_out(team: Team, invite: Invitation, members_count: int) -> InviteLinkOut:
    return InviteLinkOut(
        token=invite.token,
        path=f"/invite/{invite.token}",
        created_at=invite.created_at,
        expires_at=invite.expires_at,
        member_limit=team.member_limit,
        members_count=members_count,
        free_seats=max(team.member_limit - members_count, 0),
    )


@router.get("/teams/{team_id}/invite", response_model=InviteLinkOut)
async def get_team_invite(team_id: int, _: InviteManager, db: DbSession):
    """Текущая действующая ссылка команды (при необходимости выпускается новая)."""
    team, invite, count = await service.get_or_issue(db, team_id)
    await db.commit()
    return _to_out(team, invite, count)


@router.post(
    "/teams/{team_id}/invite/reissue",
    response_model=InviteLinkOut,
    status_code=status.HTTP_201_CREATED,
)
async def reissue_team_invite(team_id: int, _: InviteManager, db: DbSession):
    """Отзывает прежнюю ссылку и выпускает новую."""
    team, invite, count = await service.reissue(db, team_id)
    await db.commit()
    return _to_out(team, invite, count)


Student = Annotated[User, Depends(require(Action.INVITE_ACCEPT))]


@router.get("/invites/{token}", response_model=InvitePreviewOut)
async def preview_invite(token: str, db: DbSession):
    """Без авторизации. Для известного токена всегда 200 с полем state."""
    info = await service.inspect_invite(db, token)
    return InvitePreviewOut(
        state=info.state,
        team_name=info.team.name,
        project_name=info.project.name,
        curator_name=await service.curator_name(db, info.project),
        members_count=info.members_count,
        member_limit=info.team.member_limit,
    )


@router.post("/invites/{token}/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_by_invite(token: str, body: InviteRegisterIn, db: DbSession):
    """Создаёт Студента без команды и сразу выдаёт токен. В команду добавляет только accept."""
    access_token = await service.register_student(db, token, body)
    await db.commit()

    expire_time = settings.ACCESS_TOKEN_EXP_MINUTES * 60

    return TokenResponse(access_token=access_token, expires_in=expire_time)


@router.post("/invites/{token}/accept", response_model=AcceptOut)
async def accept_invite(token: str, user: Student, db: DbSession):
    member = await service.accept_invite(db, token, user)
    await db.commit()
    return AcceptOut(team_id=member.team_id, project_id=member.project_id, role=member.role)