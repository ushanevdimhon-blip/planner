"""Матрица «действие → роли». Не требует БД.

EXPECTED намеренно написана отдельно от MATRIX и повторяет docs/permissions.md:
случайная правка матрицы в коде ломает тест, а осознанная правит оба места.
"""
import pytest

from app.core.permissions import GLOBAL_ACTIONS, MATRIX, Action, Role, can, require

R, A = Role, Action
TEAM = {R.ORGANIZER, R.CURATOR, R.TEAMLEAD, R.STUDENT}

EXPECTED = {
    A.USER_CREATE: {R.ADMIN},
    A.SCHEDULE_VIEW: TEAM | {R.CUSTOMER},
    A.SCHEDULE_MARK_OWN: TEAM | {R.CUSTOMER},
    A.PROJECT_CREATE: {R.ORGANIZER},
    Action.PROJECT_DELETE: {R.ORGANIZER},
    Action.PROJECT_UPDATE: {R.ORGANIZER},
    Action.PROJECT_VIEW: TEAM,
    Action.TEAM_LIST: {R.ORGANIZER, R.CURATOR},
    Action.TEAM_CREATE: {R.ORGANIZER},
    Action.TEAM_DELETE: {R.ORGANIZER},
    A.TEAM_UPDATE_MEMBERS: {R.ORGANIZER, R.CURATOR},
    A.TEAM_ASSIGN_ROLE: {R.ORGANIZER, R.CURATOR},
    A.INVITE_MANAGE: {R.ORGANIZER},
    A.INVITE_ACCEPT: {R.STUDENT},
    A.WORKSPACE_ENTER: TEAM,
    A.TASK_WRITE: {R.TEAMLEAD},
    A.SPRINT_MOVE_TASK: {R.ORGANIZER, R.CURATOR, R.TEAMLEAD},
    A.SPRINT_CLOSE: {R.CURATOR, R.TEAMLEAD},
    A.KANBAN_MOVE: {R.TEAMLEAD, R.STUDENT},
    A.KANBAN_CONFIGURE: {R.CURATOR, R.TEAMLEAD},
    A.PROTOCOL_WRITE: {R.TEAMLEAD},
    A.SUBTASK_TOGGLE: TEAM,
    Action.PROTOCOL_VIEW: TEAM,
    Action.ORGANIZATION_CREATE: {R.ADMIN},
    Action.ORGANIZATION_VIEW: {R.ADMIN, R.ORGANIZER, R.CUSTOMER, R.CURATOR, R.TEAMLEAD, R.STUDENT},
    A.TASK_VIEW: TEAM,
    A.SPRINT_CREATE: {R.ORGANIZER, R.CURATOR, R.TEAMLEAD},
    A.SPRINT_VIEW: TEAM,
}


def test_every_action_has_expectation():
    assert set(Action) == set(MATRIX) == set(EXPECTED)


@pytest.mark.parametrize("action", list(Action))
@pytest.mark.parametrize("role", list(Role))
def test_role_x_action(role, action):
    assert can(role, action) is (role in EXPECTED[action])


def test_admin_manages_users_and_organizations():
    allowed = {a for a in Action if can(Role.ADMIN, a)}
    assert allowed == {Action.USER_CREATE, Action.ORGANIZATION_CREATE, Action.ORGANIZATION_VIEW}

def test_customer_limited_actions():
    allowed = {a for a in Action if can(Role.CUSTOMER, a)}
    assert allowed == {Action.SCHEDULE_VIEW, Action.SCHEDULE_MARK_OWN, Action.ORGANIZATION_VIEW}


def test_only_teamlead_writes_protocols():
    assert {r for r in Role if can(r, Action.PROTOCOL_WRITE)} == {Role.TEAMLEAD}


def test_every_team_participant_toggles_subtasks():
    assert {r for r in Role if can(r, Action.SUBTASK_TOGGLE)} == {
        Role.ORGANIZER, Role.CURATOR, Role.TEAMLEAD, Role.STUDENT}


def test_only_teamlead_writes_tasks():
    assert {r for r in Role if can(r, Action.TASK_WRITE)} == {Role.TEAMLEAD}


def test_organizer_cannot_configure_kanban_or_close_sprint():
    assert not can(Role.ORGANIZER, Action.KANBAN_CONFIGURE)
    assert not can(Role.ORGANIZER, Action.SPRINT_CLOSE)


def test_student_cannot_manage_sprint_or_team():
    for a in (A.SPRINT_MOVE_TASK, A.SPRINT_CLOSE, A.TEAM_UPDATE_MEMBERS, A.TEAM_ASSIGN_ROLE):
        assert not can(Role.STUDENT, a)


def test_invite_accept_is_global_and_student_only():
    assert A.INVITE_ACCEPT in GLOBAL_ACTIONS
    assert {r for r in Role if can(r, A.INVITE_ACCEPT)} == {R.STUDENT}


@pytest.mark.parametrize("action", [a for a in Action if a not in GLOBAL_ACTIONS])
def test_require_refuses_contextual_actions(action):
    with pytest.raises(AssertionError):
        require(action)

