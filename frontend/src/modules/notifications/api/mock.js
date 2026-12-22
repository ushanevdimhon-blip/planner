// Заглушки (данные в localStorage). Вкладки общаются через BroadcastChannel,
// это имитирует уведомление, пришедшее по WebSocket.
const KEY = 'mock_notifications'
const wait = () => new Promise((r) => setTimeout(r, 150))
export const channel = new BroadcastChannel('notifications-mock')

const ago = (min) => new Date(Date.now() - min * 60000).toISOString()
const seed = () => [
  { id: 3, text: 'Вас назначили ответственным по задаче: «Сверстать канбан-доску»', status: 'new', created_at: ago(5) },
  { id: 2, text: 'Вас добавили в протокол собрания «Планирование спринта»', status: 'new', created_at: ago(180) },
  { id: 1, text: 'Вас добавили в команду «Команда 1»', status: 'read', created_at: ago(60 * 26) },
]
const load = () => JSON.parse(localStorage.getItem(KEY)) || seed()
const save = (list) => localStorage.setItem(KEY, JSON.stringify(list))
const unread = (list) => list.filter((n) => n.status === 'new').length

export async function list({ limit = 20, offset = 0, status } = {}) {
  await wait()
  const all = load().filter((n) => !status || n.status === status)
  return { items: all.slice(offset, offset + limit), total: all.length, limit, offset }
}
export async function unreadCount() {
  await wait()
  return { count: unread(load()) }
}
export async function markRead(ids) {
  await wait()
  const all = load()
  let marked = 0
  all.forEach((n) => {
    if (n.status === 'new' && (!ids || ids.includes(n.id))) { n.status = 'read'; marked++ }
  })
  save(all)
  return { marked, unread: unread(all) }
}

// Только для заглушек: «прислать» уведомление
export function addTest() {
  const all = load()
  const n = { id: Date.now(), text: `Вас назначили ответственным по задаче: «Тест ${all.length + 1}»`, status: 'new', created_at: new Date().toISOString() }
  all.unshift(n)
  save(all)
  channel.postMessage(n)
  return n
}
