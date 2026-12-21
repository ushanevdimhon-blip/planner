from fastapi import FastAPI

from app.api import api_router
from app.core.exceptions import register_exception_handlers
from app.core.logger import setup_logger

from app.modules.users.models import User, Role, Organization      # noqa: F401
from app.modules.projects.models import Project                    # noqa: F401
from app.modules.teams.models import Team, TeamMember              # noqa: F401
from app.modules.tasks.models import Epic, Task, Subtask           # noqa: F401
from app.modules.invitations.models import Invitation              # noqa: F401
from app.modules.sprints.models import Sprint                      # noqa: F401
from app.modules.protocols.models import Protocol                  # noqa: F401
from app.modules.notifications.models import NotificationStatus, Notification # noqa: F401
from app.modules.schedule.models import Schedule                   # noqa: F401
from app.modules.protocols.models import Protocol, ProtocolParticipant  # noqa: F401

import app.modules.notifications.subscribers  # noqa: F401  (регистрирует подписчиков событий)

def create_app() -> FastAPI:
    setup_logger()

    app = FastAPI()

    register_exception_handlers(app)

    app.include_router(api_router)

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True) # http://localhost:8000/docs
