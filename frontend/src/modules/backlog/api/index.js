import { http } from '@/core/http'

export const getBacklog = (teamId) =>
  http.get(`/teams/${teamId}/backlog`)

export const createEpic = (teamId, data) =>
  http.post(`/teams/${teamId}/epics`, data)