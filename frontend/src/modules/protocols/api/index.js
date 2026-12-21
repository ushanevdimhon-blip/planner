import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

export const getProtocols = USE_MOCK ?
    mock.getProtocols :
    (teamId) => http.get(`/teams/${teamId}/protocols`)

export const getProtocol = USE_MOCK ?
    mock.getProtocol :
    (id) => http.get(`/protocols/${id}`)

export const updateProtocol = USE_MOCK ?
    mock.updateProtocol :
    (id, data) => http.patch(`/protocols/${id}`, data)

export const createTaskFromDecision = USE_MOCK ?
    mock.createTaskFromDecision :
    (protocolId, title) => http.post(`/protocols/${protocolId}/tasks`, { title })