import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// GET /users/me — текущий пользователь (из backend_arch.txt)
export const getMe = USE_MOCK ? mock.getMe : () => http.get('/users/me')

// Список кураторов для выбора в форме проекта.
// TODO: уточнить у бэкенда адрес и формат (здесь предположение).
export const getCurators = USE_MOCK ? mock.getCurators : () => http.get('/users?role=curator')
