import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

export const registerByInvite = USE_MOCK
  ? mock.registerByInvite
  : (token, data) => http.post(`/invites/${token}/register`, data)

export const getInvite = USE_MOCK ? mock.getInvite : (token) => http.get(`/invites/${token}`)

export const acceptInvite = USE_MOCK
  ? mock.acceptInvite
  : (token) => http.post(`/invites/${token}/accept`)

export const declineInvite = USE_MOCK
  ? mock.declineInvite
  : (token) => http.post(`/invites/${token}/decline`)

  
