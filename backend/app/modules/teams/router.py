from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.dependencies import DbSession
from app.core.permissions import Action, CurrentContext, require_in
from app.modules.teams import service
from app.modules.teams.schemas import (
    MemberAdd, MemberOut, MemberRoleIn, TeamCreate, TeamDetailOut, TeamOut, TeamUpdate,
)

router = APIRouter(tags=["teams"])

ProjectOrganizer = Annotated[CurrentContext, Depends(require_in(Action.TEAM_CREATE, project_param="project_id"))]
TeamOrganizer = Annotated[CurrentContext, Depends(require_in(Action.TEAM_CREATE, team_param="team_id"))]
ProjectLister = Annotated[CurrentContext, Depends(require_in(Action.TEAM_LIST, project_param="project_id"))]
TeamViewer = Annotated[CurrentContext, Depends(require_in(Action.PROJECT_VIEW, team_param="team_id"))]
TeamDeleter = Annotated[CurrentContext, Depends(require_in(Action.TEAM_DELETE, team_param="team_id"))]
MembersEditor = Annotated[CurrentContext, Depends(require_in(Action.TEAM_UPDATE_MEMBERS, team_param="team_id"))]
RoleAssigner = Annotated[CurrentContext, Depends(require_in(Action.TEAM_ASSIGN_ROLE, team_param="team_id"))]


@router.post("/projects/{project_id}/teams", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
async def create_team(project_id: int, data: TeamCreate, _: ProjectOrganizer, db: DbSession):
    team = await service.create_team(db, project_id, data)
    await db.commit()
    return team


@router.get("/projects/{project_id}/teams", response_model=list[TeamOut])
async def list_teams(project_id: int, ctx: ProjectLister, db: DbSession):
    return await service.list_teams(db, ctx.user, project_id)


@router.get("/teams/{team_id}", response_model=TeamDetailOut)
async def get_team(team_id: int, ctx: TeamViewer, db: DbSession):
    return await service.get_team(db, ctx.user, team_id)


@router.delete("/teams/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_team(team_id: int, ctx: TeamDeleter, db: DbSession):
    team = await service.get_team(db, ctx.user, team_id)
    await db.delete(team)
    await db.commit()


@router.patch("/teams/{team_id}", response_model=TeamOut)
async def update_team(team_id: int, data: TeamUpdate, _: TeamOrganizer, db: DbSession):
    team = await service.update_team(db, team_id, data)
    await db.commit()
    return team


@router.post("/teams/{team_id}/members", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
async def add_member(team_id: int, data: MemberAdd, ctx: MembersEditor, db: DbSession):
    member = await service.add_member(db, team_id, data.user_id, ctx.user.id)
    await db.commit()
    return member


@router.delete("/teams/{team_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(team_id: int, user_id: int, ctx: MembersEditor, db: DbSession):
    await service.remove_member(db, team_id, user_id, ctx.user.id)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/teams/{team_id}/members/{user_id}/role", response_model=MemberOut)
async def set_member_role(team_id: int, user_id: int, data: MemberRoleIn,
                          ctx: RoleAssigner, db: DbSession):
    member = await service.set_member_role(db, team_id, user_id, data.role, ctx.user.id)
    await db.commit()
    return member
