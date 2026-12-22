import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'
import { normalizeSchedule } from './normalize'
import { HOURS, pad, toISODate } from '@/core/dates'

// Бэкенд (модуль schedule): GET /schedule?week=ГГГГ-ММ-ДД, PUT /schedule/slots
export const getSchedule = USE_MOCK
  ? mock.getSchedule
  : async (week) => normalizeSchedule(await http.get(`/schedule?week=${week}`))

// Бэкенд принимает слоты вида { start, free }: free = true (свободен) или false (занят).
// Отправляем состояние каждого часа недели, чтобы отметки и снятые отметки сохранялись одинаково.
function weekSlots(week, freeKeys) {
  const free = new Set(freeKeys)
  const [y, m, d] = week.split('-').map(Number)
  const out = []
  for (let day = 0; day < 7; day++) {
    const date = toISODate(new Date(y, m - 1, d + day))
    for (const h of HOURS) {
      const key = `${date}T${pad(h)}:00`
      out.push({ start: `${key}:00`, free: free.has(key) })
    }
  }
  return out
}

export const saveSlots = USE_MOCK
  ? mock.saveSlots
  : (week, slots) => http.put('/schedule/slots', { week_start: week, slots: weekSlots(week, slots) })
