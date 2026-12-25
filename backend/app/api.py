from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.invitations.router import router as invitation_router
from app.modules.projects.router import router as project_router
from app.modules.teams.router import router as team_router
from app.modules.users.router import router as user_router
from app.modules.organizations.router import router as organization_router
from app.modules.protocols.router import router as protocol_router
from app.modules.schedule.router import router as schedule_router
from app.modules.tasks.router import router as tasks_router
from app.modules.notifications.router import router as notification_router
from app.realtime.router import router as ws_router
from app.modules.sprints.router import router as sprint_router
from app.modules.kanban.router import router as kanban_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(invitation_router)
api_router.include_router(project_router)
api_router.include_router(team_router)
api_router.include_router(user_router)
api_router.include_router(organization_router)
api_router.include_router(protocol_router)
api_router.include_router(schedule_router)
api_router.include_router(tasks_router)
api_router.include_router(notification_router)
api_router.include_router(ws_router)
api_router.include_router(sprint_router)
api_router.include_router(kanban_router)