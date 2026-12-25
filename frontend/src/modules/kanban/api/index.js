import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

const DEFAULT_FIELDS = ['assignee', 'tags']

// Бэкенд отдаёт доску колонками {sprint, columns:[{status, tasks}]}.
// Приводим к плоскому списку карточек, с которым работает интерфейс.
async function getBoard(teamId) {
  const board = await http.get(`/teams/${teamId}/kanban`)
  const sprint = board.sprint
  const tasks = sprint
    ? board.columns.flatMap((col) =>
        col.tasks.map((t) => ({ ...t, status: col.status, assignee_id: t.assignee?.id ?? null, sprint_id: sprint.id })))
    : []
  return { sprint, tasks }
}

// Маршруты бэкенда. Настроек доски на бэкенде пока нет (в правах есть kanban:configure,
// маршрута нет), поэтому набор полей карточки хранится в браузере.
const real = {
  getBoard,
  getMembers: async (teamId) => (await http.get(`/teams/${teamId}`)).members,
  moveTask: (teamId, taskId, status) => http.patch(`/kanban/tasks/${taskId}/move`, { status }),
  removeFromSprint: (teamId, sprintId, taskId) => http.delete(`/sprints/${sprintId}/tasks/${taskId}`),
  createSprint: (teamId, data) => http.post(`/teams/${teamId}/sprints`, data), // { name, start_date, end_date }
  closeSprint: (teamId, sprintId, { move_to }) => http.post(`/sprints/${sprintId}/close`, { strategy: move_to }),
  getSettings: async (teamId) => {
    try {
      return { fields: JSON.parse(localStorage.getItem(`kanban_fields_${teamId}`)) || DEFAULT_FIELDS }
    } catch {
      return { fields: DEFAULT_FIELDS }
    }
  },
  saveSettings: async (teamId, fields) => localStorage.setItem(`kanban_fields_${teamId}`, JSON.stringify(fields)),
}

export const api = USE_MOCK ? mock : real
