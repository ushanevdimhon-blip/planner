from datetime import date, datetime, time, timedelta

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import ROLE_BY_NAME, Role
from app.modules.projects.models import Project
from app.modules.schedule.models import Schedule
from app.modules.schedule.schemas import (
    ParticipantOut, ScheduleOut, SlotIn, SlotsUpdateOut,
)
from app.modules.teams.models import TeamMember
from app.modules.users.models import Role as RoleRow, User

HOUR = timedelta(hours=1)
_NAME = {role: name for name, role in ROLE_BY_NAME.items()}
CURATOR_NAME = _NAME[Role.CURATOR]
CUSTOMER_NAME = _NAME[Role.CUSTOMER]
ORGANIZER_NAME = _NAME[Role.ORGANIZER]

GROUPS = {ORGANIZER_NAME: 0, CURATOR_NAME: 1, CUSTOMER_NAME: 2}
OTHERS = 3

def week_start_of(day: date) -> date:
    """Понедельник недели, в которую входит day."""
    return day - timedelta(days=day.weekday())


# ---------------------------------------------------------------- №84: отметка слотов

async def update_slots(db: AsyncSession, user: User, items: list[SlotIn]) -> SlotsUpdateOut:
    """Отмечает или снимает свободные часы ТЕКУЩЕГО пользователя (user_id в запросе нет).
    Запись в таблице = свободный час. Операция идемпотентна."""
    wanted = {item.start: item.free for item in items}  # дубль в запросе: побеждает последнее значение
    to_mark = [start for start, free in wanted.items() if free]
    to_unmark = [start for start, free in wanted.items() if not free]

    marked = 0
    if to_mark:
        result = await db.execute(
            pg_insert(Schedule)
            .values([{"user_id": user.id, "start_time": s, "end_time": s + HOUR} for s in to_mark])
            .on_conflict_do_nothing()  # час уже отмечен (в том числе параллельным запросом): без дубля
            .returning(Schedule.start_time)
        )
        marked = len(result.all())

    unmarked = 0
    if to_unmark:
        result = await db.execute(
            delete(Schedule)
            .where(Schedule.user_id == user.id, Schedule.start_time.in_(to_unmark))
            .returning(Schedule.start_time)
        )
        unmarked = len(result.all())

    return SlotsUpdateOut(marked=marked, unmarked=unmarked)


# ---------------------------------------------------------------- №85: матрица недели

async def get_matrix(db: AsyncSession, requested: date | None) -> ScheduleOut:
    """Матрица доступности по ВСЕМ проектам. Намеренное исключение из правил видимости
    (visible_*): расписание общее, но в нём только ФИО, проекты и свободные часы."""
    start = week_start_of(requested or date.today())
    days = [start + timedelta(days=i) for i in range(7)]
    week_from = datetime.combine(start, time.min)
    week_to = week_from + timedelta(days=7)

    people: dict[int, dict] = {}

    def person(user_id, last_name, first_name, middle_name, group):
        entry = people.setdefault(user_id, {
            "user_id": user_id, "last_name": last_name, "first_name": first_name,
            "middle_name": middle_name, "projects": set(), "group": group,
        })
        entry["group"] = min(entry["group"], group)
        return entry

    # Организаторы, Кураторы, Заказчики: закреплены сверху, проектов может не быть
    rows = await db.execute(
        select(User.id, User.last_name, User.first_name, User.middle_name, RoleRow.name)
        .join(RoleRow, RoleRow.id == User.role_id)
        .where(RoleRow.name.in_(list(GROUPS)))
    )
    for uid, last, first, middle, role_name in rows:
        person(uid, last, first, middle, GROUPS[role_name])

    # Проекты кураторов
    rows = await db.execute(
        select(User.id, User.last_name, User.first_name, User.middle_name, Project.name)
        .join(Project, Project.curator_id == User.id)
    )
    for uid, last, first, middle, project_name in rows:
        person(uid, last, first, middle, GROUPS[CURATOR_NAME])["projects"].add(project_name)

    # Тимлиды и Студенты: участники команд (без команды в матрице не показываются)
    rows = await db.execute(
        select(User.id, User.last_name, User.first_name, User.middle_name, Project.name)
        .join(TeamMember, TeamMember.user_id == User.id)
        .join(Project, Project.id == TeamMember.project_id)
    )
    for uid, last, first, middle, project_name in rows:
        person(uid, last, first, middle, OTHERS)["projects"].add(project_name)

    slots: dict[int, list[datetime]] = {uid: [] for uid in people}
    if people:
        rows = await db.execute(
            select(Schedule.user_id, Schedule.start_time)
            .where(Schedule.user_id.in_(list(people)),
                   Schedule.start_time >= week_from, Schedule.start_time < week_to)
            .order_by(Schedule.start_time)
        )
        for uid, start_time in rows:
            slots[uid].append(start_time)

    ordered = sorted(
        people.values(),
        key=lambda p: (p["group"], p["last_name"].lower(), p["first_name"].lower(), p["user_id"]),
    )
    return ScheduleOut(
        week_start=start,
        days=days,
        participants=[
            ParticipantOut(
                user_id=p["user_id"], last_name=p["last_name"], first_name=p["first_name"],
                middle_name=p["middle_name"], projects=sorted(p["projects"]),
                pinned=p["group"] < OTHERS, slots=slots[p["user_id"]],
            )
            for p in ordered
        ],
    )
