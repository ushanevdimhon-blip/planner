// WebSocket с автоматическим переподключением (пауза 1, 2, 4 … 30 секунд).
export function createSocket(path, { onMessage, onOpen, onStatus }) {
  let ws = null
  let timer = null
  let attempt = 0
  let stopped = false

  function connect() {
    const url = new URL(path, location.href)
    url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const token = localStorage.getItem('access_token')
    if (token) url.searchParams.set('token', token)

    ws = new WebSocket(url)
    ws.onopen = () => {
      const reconnected = attempt > 0
      attempt = 0
      onStatus?.('online')
      onOpen?.(reconnected)
    }
    ws.onmessage = (e) => {
      try {
        onMessage(JSON.parse(e.data))
      } catch (err) {
        console.warn('Не удалось обработать событие', err)
      }
    }
    ws.onclose = (e) => {
      if (stopped) return
      onStatus?.('offline')
      // 1008 и 44xx: сервер отказал в доступе, повторять бессмысленно
      if (e.code === 1008 || (e.code >= 4400 && e.code < 4500)) return
      timer = setTimeout(connect, Math.min(1000 * 2 ** attempt++, 30000))
    }
  }

  connect()
  return {
    close() {
      stopped = true
      clearTimeout(timer)
      ws?.close()
    },
  }
}
