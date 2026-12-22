import { http } from '@/core/http'

// Бэклог
export const getBacklog = (teamId) =>
  http.get(`/teams/${teamId}/backlog`)

// Большие задачи
export const createEpic = (teamId, data) =>
  http.post(`/teams/${teamId}/epics`, data)

export const getEpic = (epicId) =>
  http.get(`/epics/${epicId}`)

// Команда и её участники
export const getTeam = (teamId) =>
  http.get(`/teams/${teamId}`)

// Задачи
export const createTask = (teamId, data) =>
  http.post(`/teams/${teamId}/tasks`, data)

export const getTask = (taskId) =>
  http.get(`/tasks/${taskId}`)

export const updateTask = (taskId, data) =>
  http.patch(`/tasks/${taskId}`, data)

// Подзадачи
export const createSubtask = (taskId, data) =>
  http.post(`/tasks/${taskId}/subtasks`, data)

export const updateSubtask = (subtaskId, data) =>
  http.patch(`/subtasks/${subtaskId}`, data)

export const toggleSubtask = (subtaskId, isDone) =>
  http.patch(`/subtasks/${subtaskId}/done`, {
    is_done: isDone
  })

export const closeTask = (taskId) =>
  http.post(`/tasks/${taskId}/close`)

// Спринты
export const getCurrentSprint = (teamId) =>
  http.get(`/teams/${teamId}/sprints/current`)

export const moveTasksToSprint = (sprintId, taskIds) =>
  http.post(`/sprints/${sprintId}/tasks`, {
    task_ids: taskIds
  })