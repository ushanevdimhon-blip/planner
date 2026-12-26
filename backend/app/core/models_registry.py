"""Регистрация всех моделей для SQLAlchemy metadata.

Импортируется в seed_demo.py и других скриптах, чтобы Base.metadata
содержал все таблицы (иначе drop_all/create_all работают некорректно).
"""
from app.modules.users.models import User, Role, Organization
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember
from app.modules.protocols.models import Protocol, ProtocolParticipant
from app.modules.tasks.models import Epic, Task, Subtask
from app.modules.sprints.models import Sprint
from app.modules.notifications.models import Notification
from app.modules.schedule.models import Schedule
from app.modules.invitations.models import Invitation

__all__ = [
    "User", "Role", "Organization",
    "Project", "Team", "TeamMember",
    "Protocol", "ProtocolParticipant",
    "Epic", "Task", "Subtask",
    "Sprint",
    "Notification", "Schedule", "Invitation",
]