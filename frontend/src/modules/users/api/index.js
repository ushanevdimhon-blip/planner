import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// GET /users/me — текущий пользователь
export const getMe = USE_MOCK ? mock.getMe : () => http.get('/users/me')

// Список кураторов для выбора в форме проекта.
// TODO: уточнить адрес у бэкенда (здесь предположение). Ответ приводим к { id, full_name }.
export const getCurators = USE_MOCK
  ? mock.getCurators
  : async () => {
      const data = await http.get('/users?role=curator')
      const list = Array.isArray(data) ? data : (data?.items ?? data?.results ?? data?.users ?? [])
      return list
        .map((item) => item.user ?? item)
        .filter((u) => !u.role || u.role === 'curator')
        .map((u) => {
          const id = u.id ?? u.user_id
          const name = u.full_name || [u.last_name, u.first_name].filter(Boolean).join(' ') || u.login
          return { id, full_name: name || `Пользователь №${id}` }
        })
    }
