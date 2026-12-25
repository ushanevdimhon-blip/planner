import { API_URL } from './config'
import router from '@/router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message)
    this.status = status
    this.data = data
  }
}

async function request(method, path, body) {
  const headers = {
    'Content-Type': 'application/json'
  }

  const token = localStorage.getItem('access_token')

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const res = await fetch(API_URL + path, {
    method,
    headers,
    body: body === undefined
      ? undefined
      : JSON.stringify(body)
  })

  const data = res.status === 204
    ? null
    : await res.json().catch(() => null)

  if (!res.ok) {
    const detail = data?.detail

    const isLoginRequest = path.startsWith('/auth/login')

    // Неправильный текущий пароль при смене пароля
    const isWrongCurrentPassword =
      path === '/auth/change-password' &&
      res.status === 401 &&
      detail === 'Invalid credentials'

    // Выходим только при проблеме авторизации,
    // а не при неправильном текущем пароле
    if (
      res.status === 401 &&
      token &&
      !isLoginRequest &&
      !isWrongCurrentPassword
    ) {
      const current = router.currentRoute.value

      useAuthStore().logout()

      if (current.path !== '/login') {
        router.push({
          path: '/login',
          query: {
            redirect: current.fullPath
          }
        })
      }
    }
    // FastAPI отдаёт текст ошибки в поле detail
    const detail = data?.detail

    const message =
      typeof detail === 'string'
        ? detail
        : Array.isArray(detail)
          ? detail.map((d) => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`).join('; ')
          : 'Ошибка запроса'
          ? detail.map(
              d => `${(d.loc || []).slice(1).join('.')}: ${d.msg}`
            ).join('; ')
          : 'Ошибка запроса'

    throw new ApiError(message, res.status, data)
  }

  return data
}

export const http = {
  get: (path) => request('GET', path),

  post: (path, body) =>
    request('POST', path, body ?? {}),

  put: (path, body) =>
    request('PUT', path, body),

  patch: (path, body) =>
    request('PATCH', path, body),

  delete: (path) =>
    request('DELETE', path),
}