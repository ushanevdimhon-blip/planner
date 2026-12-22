import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import { connect, disconnect, on } from '@/core/ws'
import { USE_MOCK } from '@/core/config'
import { api } from '../api'
import { channel } from '../api/mock'

const PAGE = 20

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref([]) // от новых к старым
  const total = ref(0)
  const unread = ref(0)
  const loading = ref(false)
  const error = ref('')
  const hasMore = computed(() => items.value.length < total.value)
  let offs = []

  // Первая страница и счётчик (при старте и после обрыва связи)
  async function refresh() {
    loading.value = true
    try {
      const [page, count] = await Promise.all([api.list({ limit: PAGE, offset: 0 }), api.unreadCount()])
      items.value = page.items
      total.value = page.total
      unread.value = count.count
      error.value = ''
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  async function loadMore() {
    if (loading.value || !hasMore.value) return 0
    loading.value = true
    try {
      const page = await api.list({ limit: PAGE, offset: items.value.length })
      const known = new Set(items.value.map((n) => n.id))
      const fresh = page.items.filter((n) => !known.has(n.id))
      items.value.push(...fresh)
      total.value = page.total
      return fresh.length
    } catch (e) {
      error.value = e.message
      return 0
    } finally {
      loading.value = false
    }
  }

  // Для вкладки «Непрочитанные»: догружаем страницы, пока не найдём все непрочитанные
  async function loadAllUnread() {
    while (items.value.filter((n) => n.status === 'new').length < unread.value && hasMore.value) {
      if (!(await loadMore())) break
    }
  }

  // Новое уведомление из WebSocket: повторная доставка не создаёт дубль
  function push(n) {
    if (items.value.some((x) => x.id === n.id)) return
    items.value.unshift(n)
    total.value++
    if (n.status === 'new') unread.value++
  }

  async function mark(ids) {
    const targets = items.value.filter((n) => n.status === 'new' && (!ids || ids.includes(n.id)))
    if (!targets.length && ids) return
    targets.forEach((n) => (n.status = 'read')) // сразу на экране
    unread.value = Math.max(0, unread.value - targets.length)
    try {
      const res = await api.markRead(ids)
      unread.value = res.unread
    } catch (e) {
      error.value = e.message
      await refresh() // не получилось: показываем, как на самом деле
    }
  }
  const markOne = (id) => mark([id])
  const markAll = () => mark(null)

  function start() {
    stop()
    refresh()
    if (USE_MOCK) {
      const onMock = ({ data }) => push(data)
      channel.addEventListener('message', onMock)
      offs = [() => channel.removeEventListener('message', onMock)]
    } else {
      connect() // комната user:{id} подключается сервером сама
      offs = [on('notification', push), on('open', refresh)]
    }
  }
  function stop() {
    offs.forEach((off) => off())
    offs = []
    if (!USE_MOCK) disconnect()
  }

  return { items, total, unread, loading, error, hasMore, refresh, loadMore, loadAllUnread, push, markOne, markAll, start, stop }
})
