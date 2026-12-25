import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// Маршруты бэкенда: backend/app/modules/notifications/router.py
const real = {
  list: ({ limit = 20, offset = 0, status } = {}) => {
    const q = new URLSearchParams({ limit, offset })
    if (status) q.set('status', status)
    return http.get(`/notifications?${q}`) // { items, total, limit, offset }
  },
  unreadCount: () => http.get('/notifications/unread-count'), // { count }
  markRead: (ids) => http.post('/notifications/read', ids ? { ids } : { all: true }), // { marked, unread }
}

export const api = USE_MOCK ? mock : real
