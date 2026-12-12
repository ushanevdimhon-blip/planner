import { http } from '@/core/http'
import { USE_MOCK } from '@/core/config'
import * as mock from './mock'

// Бэкенд (модуль schedule, см. backend_arch.txt): GET /schedule?week=…, PUT /schedule/slots
// Форматы ниже — предположение, согласовать с бэкендом:
//   GET  -> { week_start, participants: [{ id, full_name, role }], slots: { [userId]: ["2026-12-15T16:00", ...] } }
//   PUT  <- { week: "2026-12-14", slots: ["2026-12-15T16:00", ...] }  (все свободные слоты текущего пользователя за неделю)
export const getSchedule = USE_MOCK ? mock.getSchedule : (week) => http.get(`/schedule?week=${week}`)
export const saveSlots = USE_MOCK ? mock.saveSlots : (week, slots) => http.put('/schedule/slots', { week, slots })
