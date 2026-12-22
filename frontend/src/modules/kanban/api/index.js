import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// Адреса — предложение для бэкенда: этих маршрутов в main пока нет.
const real = {
  getBoard: (teamId) => http.get(`/teams/${teamId}/kanban`),
  getMembers: async (teamId) => (await http.get(`/teams/${teamId}`)).members,
  createTask: (teamId, data) => http.post(`/teams/${teamId}/tasks`, data),
  moveTask: (teamId, taskId, status) => http.patch(`/tasks/${taskId}/status`, { status }),
  removeFromSprint: (teamId, taskId) => http.delete(`/tasks/${taskId}/sprint`),
  createSprint: (teamId, data) => http.post(`/teams/${teamId}/sprints`, data),
  closeSprint: (teamId, sprintId, data) => http.post(`/sprints/${sprintId}/close`, data),
  getSettings: (teamId) => http.get(`/teams/${teamId}/board-settings`),
  saveSettings: (teamId, fields) => http.put(`/teams/${teamId}/board-settings`, { fields }),
}

export const api = USE_MOCK ? mock : real
