"""Доступ к объекту: чужой даёт 404, свой без права даёт 403, свой с правом даёт 200."""
import pytest

pytestmark = pytest.mark.asyncio

NOT_EXISTING = 999_999

# (пользователь, маршрут, ожидаемый статус)
CASES = [
    # sprint:close в команде A1 — Куратор и Тимлид
    ("curator_a", "/_probe/teams/{a1}/sprint-close", 200),
    ("teamlead_a1", "/_probe/teams/{a1}/sprint-close", 200),
    ("organizer", "/_probe/teams/{a1}/sprint-close", 403),   # объект виден, права нет
    ("student_a1", "/_probe/teams/{a1}/sprint-close", 403),
    ("student_a2", "/_probe/teams/{a1}/sprint-close", 404),  # тот же проект, другая команда
    ("curator_b", "/_probe/teams/{a1}/sprint-close", 404),
    ("student_b1", "/_probe/teams/{a1}/sprint-close", 404),
    ("admin", "/_probe/teams/{a1}/sprint-close", 404),
    ("customer", "/_probe/teams/{a1}/sprint-close", 404),
    ("organizer", f"/_probe/teams/{NOT_EXISTING}/sprint-close", 404),

    # вход в рабочую область
    ("organizer", "/_probe/teams/{a1}/enter", 200),
    ("curator_a", "/_probe/teams/{a2}/enter", 200),          # куратор видит все команды проекта
    ("student_a1", "/_probe/teams/{a1}/enter", 200),
    ("student_a1", "/_probe/teams/{a2}/enter", 404),         # студент только в своей команде
    ("curator_b", "/_probe/teams/{a1}/enter", 404),

    # создание и правка задач: только Тимлид
    ("teamlead_a1", "/_probe/teams/{a1}/task-write", 200),
    ("curator_a", "/_probe/teams/{a1}/task-write", 403),
    ("organizer", "/_probe/teams/{a1}/task-write", 403),
    ("student_a1", "/_probe/teams/{a1}/task-write", 403),
    ("student_a2", "/_probe/teams/{a1}/task-write", 404),

    # протоколы: писать может только Тимлид
    ("teamlead_a1", "/_probe/teams/{a1}/protocol-write", 200),
    ("curator_a", "/_probe/teams/{a1}/protocol-write", 403),
    ("organizer", "/_probe/teams/{a1}/protocol-write", 403),
    ("student_a1", "/_probe/teams/{a1}/protocol-write", 403),
    ("student_b1", "/_probe/teams/{a1}/protocol-write", 404),

    # настройка канбана: Куратор и Тимлид, Организатор нет
    ("curator_a", "/_probe/teams/{a1}/kanban-configure", 200),
    ("teamlead_a1", "/_probe/teams/{a1}/kanban-configure", 200),
    ("organizer", "/_probe/teams/{a1}/kanban-configure", 403),
    ("student_a1", "/_probe/teams/{a1}/kanban-configure", 403),

    # просмотр проекта
    ("organizer", "/_probe/projects/{pa}/view", 200),
    ("curator_a", "/_probe/projects/{pa}/view", 200),
    ("student_a1", "/_probe/projects/{pa}/view", 200),
    ("student_a2", "/_probe/projects/{pa}/view", 200),
    ("curator_b", "/_probe/projects/{pa}/view", 404),
    ("student_b1", "/_probe/projects/{pa}/view", 404),
    ("admin", "/_probe/projects/{pa}/view", 404),
    ("customer", "/_probe/projects/{pa}/view", 404),
    ("organizer", f"/_probe/projects/{NOT_EXISTING}/view", 404),

    # раздел «Команды»: только Организатор и Куратор своего проекта
    ("organizer", "/_probe/projects/{pa}/teams", 200),
    ("curator_a", "/_probe/projects/{pa}/teams", 200),
    ("teamlead_a1", "/_probe/projects/{pa}/teams", 403),
    ("student_a1", "/_probe/projects/{pa}/teams", 403),
    ("curator_b", "/_probe/projects/{pa}/teams", 404),
    ("student_b1", "/_probe/projects/{pa}/teams", 404),
]


@pytest.mark.parametrize("user_key,path,expected", CASES)
async def test_context_access(client_for, world, user_key, path, expected):
    url = path.format(a1=world.team_a1.id, a2=world.team_a2.id, pa=world.project_a.id)
    client = await client_for(user_key)
    resp = await client.get(url)
    assert resp.status_code == expected, f"{user_key} {url}: {resp.text}"


async def test_effective_role_in_response(client_for, world):
    resp = await (await client_for("student_a1")).get(f"/_probe/teams/{world.team_a1.id}/enter")
    assert resp.json()["role"] == "student"
    resp = await (await client_for("teamlead_a1")).get(f"/_probe/teams/{world.team_a1.id}/enter")
    assert resp.json()["role"] == "teamlead"


async def test_curator_who_is_student_elsewhere(db, world, client_for):
    """Куратор проекта A, добавленный студентом в команду B1: в A он Куратор, в B Студент."""
    from app.modules.teams.models import TeamMember
    db.add(TeamMember(user_id=world.users["curator_a"].id, team_id=world.team_b1.id,
                      project_id=world.project_b.id, role="student"))
    await db.flush()
    c = await client_for("curator_a")
    assert (await c.get(f"/_probe/teams/{world.team_a1.id}/enter")).json()["role"] == "curator"
    assert (await c.get(f"/_probe/teams/{world.team_b1.id}/enter")).json()["role"] == "student"
    assert (await c.get(f"/_probe/teams/{world.team_b1.id}/sprint-close")).status_code == 403


@pytest.mark.parametrize("user_key,expected", [
    ("student_new", 200),    # только что зарегистрировался по ссылке
    ("student_a1", 200),     # студент другой команды (проверка «уже в команде» делает сервис)
    ("teamlead_a1", 200),    # учётная роль Студент
    ("organizer", 403),
    ("curator_a", 403),
    ("admin", 403),
    ("customer", 403),
])
async def test_invite_accept_only_for_students(client_for, user_key, expected):
    resp = await (await client_for(user_key)).get("/_probe/invite-accept")
    assert resp.status_code == expected
