// Приводит ответ бэкенда GET /schedule к виду, с которым работает страница.
//
// Бэкенд:  { week_start, days: [...], participants: [{ user_id, last_name, first_name, middle_name,
//            projects: [...], pinned, slots: [...] }] }
// Страница: { week_start, participants: [{ id, full_name, projects: [имена], pinned }],
//            slots: { [id]: ["2026-12-15T16:00", ...] } }

// Слот может прийти строкой или объектом; приводим к "ГГГГ-ММ-ДДTЧЧ:00"
export function slotKey(slot) {
  const raw = typeof slot === 'string' ? slot : (slot?.slot_start ?? slot?.start ?? slot?.datetime ?? '')
  return String(raw).replace(' ', 'T').slice(0, 16)
}

const projectName = (p) => (typeof p === 'string' ? p : (p?.name ?? p?.title ?? ''))

// Слот с free: false означает «занят», его считать свободным нельзя
const isFree = (slot) => typeof slot === 'string' || slot?.free !== false

export function normalizeSchedule(data) {
  const list = data?.participants ?? []
  const slots = {}
  const participants = list.map((p) => {
    slots[p.user_id] = (p.slots ?? []).filter(isFree).map(slotKey)
    return {
      id: p.user_id,
      full_name: [p.last_name, p.first_name].filter(Boolean).join(' '),
      projects: (p.projects ?? []).map(projectName).filter(Boolean),
      pinned: !!p.pinned,
    }
  })
  return { week_start: data?.week_start, participants, slots }
}
