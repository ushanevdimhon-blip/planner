import { http } from '@/core/http'

// Список протоколов команды
export const getProtocols = (teamId) =>
  http.get(`/teams/${teamId}/protocols`)

// Создание протокола
export const createProtocol = (teamId, data) =>
  http.post(`/teams/${teamId}/protocols`, data)

// Карточка протокола
export const getProtocol = (protocolId) =>
  http.get(`/protocols/${protocolId}`)

// Редактирование протокола
export const updateProtocol = (protocolId, data) =>
  http.patch(`/protocols/${protocolId}`, data)

// Создание задачи из протокола
export const createTaskFromDecision = (protocolId, data) =>
  http.post(`/protocols/${protocolId}/tasks`, data)