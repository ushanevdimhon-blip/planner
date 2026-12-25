import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// Регистрация по приглашению
export const registerByInvite = USE_MOCK
  ? mock.registerByInvite
  : (token, data) => http.post(`/invites/${token}/register`, data)

// Получение информации о приглашении
export async function getInvite(token) {
  if (USE_MOCK) {
    const data = await mock.getInvite(token)

    return {
      state: 'active',
      project_name: data.project,
      team_name: data.team,
      curator_name: data.curator,
      members_count: data.members?.length ?? 0,
      member_limit: data.member_limit
    }
  }

  return http.get(`/invites/${token}`)
}

// Принятие приглашения
export const acceptInvite = USE_MOCK
  ? mock.acceptInvite
  : (token) => http.post(`/invites/${token}/accept`)

// Состояния приглашения
export function inviteStateMessage(state) {
  const messages = {
    expired: 'Срок действия ссылки истёк.',
    revoked: 'Ссылка-приглашение была отозвана.',
    full: 'В команде нет свободных мест.'
  }

  return state === 'active'
    ? ''
    : messages[state] || 'Приглашение недействительно.'
}

// Обработка ошибок API
export function inviteErrorMessage(e) {
  const detail = e.data?.detail

  const messages = {
    'invitation not found': 'Приглашение не найдено.',
    'invitation link is no longer valid': 'Ссылка больше не действует.',
    'no free seats in the team': 'В команде нет свободных мест.',
    'user is already a member of a team in this project':
      'Вы уже состоите в команде этого проекта.',
    'login or email is already taken':
      'Пользователь с таким логином или почтой уже существует.',
    'organization not found': 'Организация не найдена.'
  }

  if (typeof detail === 'string' && messages[detail]) {
    return messages[detail]
  }

  if (e.status === 403) {
    return 'Принять приглашение может только студент.'
  }

  if (e.status === 401) {
    return 'Необходимо войти в аккаунт.'
  }

  if (Array.isArray(detail)) {
    return detail.map(item => {
      const field = item.loc?.at(-1) || 'Поле'
      return `${field}: ${item.msg}`
    }).join('\n')
  }

  return e.message || 'Не удалось выполнить запрос.'
}