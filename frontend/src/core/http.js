import { API_URL } from './config'
import router from '@/router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

// Единая точка для запросов к бэкенду. Модули вызывают http.get/post/..., а не fetch.

export class ApiError extends Error {
  constructor(message, status, data) {
    super(message)
    this.status = status
    this.data = data
  }
}

async function request(method, path, body) {
  const headers = { 'Content-Type': 'application/json' }
  const token = localStorage.getItem('access_token')
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(API_URL + path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    // Токен истёк (или недействителен): отправляем на вход и запоминаем,
    // куда вернуть человека после входа (например, на страницу приглашения).
    // Неверный пароль при самом входе (/auth/login) сюда не относится.
    const current = router.currentRoute.value
    if (res.status === 401 && token && !path.startsWith('/auth/login')) {
      useAuthStore().logout()
      if (current.path !== '/login') {
        router.push({ path: '/login', query: { redirect: current.fullPath } })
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
    throw new ApiError(message, res.status, data)
  }
  return data
}

export const http = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body ?? {}),
  put: (path, body) => request('PUT', path, body),
  patch: (path, body) => request('PATCH', path, body),
  delete: (path) => request('DELETE', path),
}
