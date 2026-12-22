// Заглушки (данные в localStorage). Как и на бэкенде, уведомления личные:
// у каждого тестового пользователя (роль из переключателя в шапке) свой список.
// Вкладки общаются через BroadcastChannel: так имитируется уведомление по WebSocket.
import { getMockUser } from '@/core/mockRole'

const wait = () => new Promise((r) => setTimeout(r, 150))
const key = (user) => `mock_notifications_${user}`
const channel = new BroadcastChannel('notifications-mock')
const listeners = new Set() // подписчики в этой же вкладке (BroadcastChannel их не уведомляет)

const ago = (min) => new Date(Date.now() - min * 60000).toISOString()
const SEED = {
  teamlead: [
    { id: 2, text: 'Вас добавили в протокол собрания «Планирование спринта»', status: 'new', created_at: ago(180) },
    { id: 1, text: 'Вас добавили в команду «Команда 1»', status: 'read', created_at: ago(60 * 26) },
  ],
  student: [
    { id: 3, text: 'Вас назначили ответственным по задаче: «Макет страницы входа»', status: 'new', created_at: ago(5) },
    { id: 1, text: 'Вас добавили в команду «Команда 1»', status: 'read', created_at: ago(60 * 26) },
  ],
  student2: [{ id: 1, text: 'Вас добавили в команду «Команда 1»', status: 'read', created_at: ago(60 * 26) }],
}
const load = (user) => JSON.parse(localStorage.getItem(key(user))) || SEED[user] || []
const save = (user, list) => localStorage.setItem(key(user), JSON.stringify(list))
const unread = (list) => list.filter((n) => n.status === 'new').length

export async function list({ limit = 20, offset = 0, status } = {}) {
  await wait()
  const all = load(getMockUser()).filter((n) => !status || n.status === status)
  return { items: all.slice(offset, offset + limit), total: all.length, limit, offset }
}
export async function unreadCount() {
  await wait()
  return { count: unread(load(getMockUser())) }
}
export async function markRead(ids) {
  await wait()
  const user = getMockUser()
  const all = load(user)
  let marked = 0
  all.forEach((n) => {
    if (n.status === 'new' && (!ids || ids.includes(n.id))) { n.status = 'read'; marked++ }
  })
  save(user, all)
  return { marked, unread: unread(all) }
}

// Новое уведомление для пользователя `user`: сохраняем и «присылаем по WebSocket»
export function notify(user, text) {
  const all = load(user)
  const n = { id: Date.now(), text, status: 'new', created_at: new Date().toISOString() }
  all.unshift(n)
  save(user, all)
  const message = { user, notification: n }
  channel.postMessage(message)
  listeners.forEach((fn) => fn(message))
  return n
}

// Подписка на «WebSocket»: только уведомления текущего тестового пользователя
export function onMockNotification(fn) {
  const handler = (message) => message.user === getMockUser() && fn(message.notification)
  listeners.add(handler)
  const onChannel = ({ data }) => handler(data)
  channel.addEventListener('message', onChannel)
  return () => {
    listeners.delete(handler)
    channel.removeEventListener('message', onChannel)
  }
}

// Только для заглушек: кнопка «Тест: прислать уведомление»
export const addTest = () => notify(getMockUser(), `Вас назначили ответственным по задаче: «Тест ${Date.now() % 1000}»`)
