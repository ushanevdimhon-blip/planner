// Единое WebSocket-соединение (уведомления, канбан).
//   connect() после входа, disconnect() при выходе
//   subscribe('team:5') / unsubscribe('team:5'): комнаты; подписки восстанавливаются после переподключения
//   on('notification', fn) / on('open', fn): возвращает функцию отписки
// Комната user:{id} подключается сервером автоматически.
const TOKEN_KEY = 'access_token'

const listeners = new Map()   // type -> Set<fn>
const rooms = new Set()
let socket = null
let wanted = false
let attempt = 0
let timer = null

const emit = (type, data) => listeners.get(type)?.forEach((fn) => fn(data))

const send = (obj) => {
  if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(obj))
}

const url = (token) => {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  return `${proto}://${location.host}/ws?token=${encodeURIComponent(token)}`
}

function open() {
  const token = localStorage.getItem(TOKEN_KEY)
  if (!token || socket) return
  socket = new WebSocket(url(token))

  socket.onopen = () => {
    attempt = 0
    rooms.forEach((room) => send({ action: 'subscribe', room }))
    emit('open')              // подписчики перезапрашивают данные, пропущенные за время разрыва
  }
  socket.onmessage = (e) => {
    try {
      const msg = JSON.parse(e.data)
      if (msg.type) emit(msg.type, msg.data ?? msg)
    } catch { /* игнорируем мусор */ }
  }
  socket.onclose = (e) => {
    socket = null
    if (!wanted || e.code === 1008) return          // 1008: токен не принят, не долбим сервер
    const delay = Math.min(30000, 1000 * 2 ** attempt++)
    timer = setTimeout(open, delay)
  }
}

export function connect() {
  wanted = true
  open()
}

export function disconnect() {
  wanted = false
  clearTimeout(timer)
  rooms.clear()
  socket?.close()
  socket = null
}

export function subscribe(room) {
  rooms.add(room)
  send({ action: 'subscribe', room })
}

export function unsubscribe(room) {
  rooms.delete(room)
  send({ action: 'unsubscribe', room })
}

export function on(type, fn) {
  if (!listeners.has(type)) listeners.set(type, new Set())
  listeners.get(type).add(fn)
  return () => listeners.get(type).delete(fn)
}
