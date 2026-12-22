import { http } from '@/core/http'

// Команды
export const getTeam = (teamId) =>
  http.get(`/teams/${teamId}`)

export const createTeam = (projectId, data) =>
  http.post(`/projects/${projectId}/teams`, data)

export const updateTeam = (teamId, data) =>
  http.patch(`/teams/${teamId}`, data)

// Участники команды
export const addTeamMember = (teamId, userId) =>
  http.post(`/teams/${teamId}/members`, {
    user_id: userId
  })

export const removeTeamMember = (teamId, userId) =>
  http.delete(`/teams/${teamId}/members/${userId}`)

export const updateMemberRole = (teamId, userId, role) =>
  http.patch(`/teams/${teamId}/members/${userId}/role`, {
    role
  })

// Ссылки-приглашения
export const getTeamInvite = (teamId) =>
  http.get(`/teams/${teamId}/invite`)

export const reissueTeamInvite = (teamId) =>
  http.post(`/teams/${teamId}/invite/reissue`)