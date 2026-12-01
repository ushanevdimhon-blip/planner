"""Видимость данных: какие проекты и команды пользователь вообще может видеть.

Правила совпадают с get_effective_role (docs/permissions.md):
  Организатор         — всё;
  Куратор             — свои проекты (projects.curator_id) и все их команды;
  Тимлид, Студент     — проекты и команды, где состоят (team_members);
  Администратор       — ничего.
Куратор, который в другом проекте участвует как студент, видит и то и другое.

Все списочные запросы и запросы «по id» обязаны строиться поверх этих функций.
Чужой объект тогда просто не находится, и роутер отдаёт 404.
"""
from sqlalchemy import Select, exists, false, or_, select

from app.core.permissions import Role, account_role
from app.modules.projects.models import Project
from app.modules.teams.models import Team, TeamMember


def visible_projects(user) -> Select:
    role = account_role(user)
    if role is Role.ORGANIZER:
        return select(Project)
    if role in (Role.ADMIN, Role.CUSTOMER):
        return select(Project).where(false())
    is_member = exists().where(
        TeamMember.project_id == Project.id, TeamMember.user_id == user.id
    )
    return select(Project).where(or_(Project.curator_id == user.id, is_member))


def visible_teams(user) -> Select:
    role = account_role(user)
    if role is Role.ORGANIZER:
        return select(Team)
    if role in (Role.ADMIN, Role.CUSTOMER):
        return select(Team).where(false())
    curated = Team.project_id.in_(select(Project.id).where(Project.curator_id == user.id))
    is_member = exists().where(TeamMember.team_id == Team.id, TeamMember.user_id == user.id)
    return select(Team).where(or_(curated, is_member))


def visible_team_ids(user) -> Select:
    """Подзапрос для задач, спринтов, протоколов:
    .where(Task.team_id.in_(visible_team_ids(user)))"""
    return visible_teams(user).with_only_columns(Team.id)
