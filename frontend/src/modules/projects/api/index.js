import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// Бэкенд (модуль projects, см. backend_arch.txt):
//   GET/POST /projects, GET/PATCH /projects/{id}, GET /projects/{id}/teams
// Форма ответов (my_role, my_team_id, curator) — предположение, согласовать с бэкендом.
export const getProjects = USE_MOCK ? mock.getProjects : () => http.get('/projects')
export const getProject = USE_MOCK ? mock.getProject : (id) => http.get(`/projects/${id}`)
export const createProject = USE_MOCK ? mock.createProject : (data) => http.post('/projects', data)
export const updateProject = USE_MOCK
  ? mock.updateProject
  : (id, data) => http.patch(`/projects/${id}`, data)
// Удаление (только Организатор). Маршрутов DELETE на бэкенде пока нет: согласовать с бэкендом.
export const deleteProject = USE_MOCK ? mock.deleteProject : (id) => http.delete(`/projects/${id}`)
export const deleteTeam = USE_MOCK ? mock.deleteTeam : (id) => http.delete(`/teams/${id}`)
export const getProjectTeams = USE_MOCK
  ? mock.getProjectTeams
  : (id) => http.get(`/projects/${id}/teams`)
