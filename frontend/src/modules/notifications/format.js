const fmt = new Intl.DateTimeFormat('ru-RU', {
  day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit',
})

// "2026-12-22T14:05:00+00:00" -> "22.12.2026, 14:05"
export const formatDateTime = (iso) => (iso ? fmt.format(new Date(iso)) : '')
