import { getMockRole } from '@/core/mockRole'
import { MOCK_USER_IDS } from '@/modules/users/api/mock'
import { HOURS, pad, toISODate } from '@/core/dates'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

const PARTICIPANTS = [
  { id: 10, full_name: 'Смирнова Е.', role: 'curator' },
  { id: 20, full_name: 'Громов В.', role: 'customer' },
  { id: 1, full_name: 'Иванов А.', role: 'student' },
  { id: 2, full_name: 'Петрова М.', role: 'student' },
  { id: 3, full_name: 'Козлов Д.', role: 'student' },
]

// То, что пользователь сохранил, хранится в памяти: после перезагрузки страницы сбрасывается.
const saved = {}

// Свободное время других участников: любая неделя заполняется по простому правилу.
function generated(userId, weekStart) {
  const [y, m, d] = weekStart.split('-').map(Number)
  const weekNo = Math.floor(new Date(y, m - 1, d).getTime() / 604800000)
  const out = []
  for (let day = 0; day < 7; day++) {
    const iso = toISODate(new Date(y, m - 1, d + day))
    for (const h of HOURS) {
      let free = day < 5 ? (userId * 13 + day * 7 + h * 11 + weekNo) % 6 < 3 : (userId + h + day) % 5 === 0
      // Для проверки: во вторник и четверг в 16:00 и 17:00 свободны все, кроме вас.
      // Отметьте эти часы у себя — внизу подсветится общее окно.
      if ((day === 1 || day === 3) && (h === 16 || h === 17)) free = true
      if (free) out.push(`${iso}T${pad(h)}:00`)
    }
  }
  return out
}

export async function getSchedule(weekStart) {
  await delay(400)
  const role = getMockRole()
  if (role === 'none') return { week_start: weekStart, participants: [], slots: {} }
  const myId = MOCK_USER_IDS[role]
  const slots = {}
  for (const p of PARTICIPANTS) {
    slots[p.id] = p.id === myId ? (saved[`${p.id}|${weekStart}`] ?? []) : generated(p.id, weekStart)
  }
  return { week_start: weekStart, participants: PARTICIPANTS, slots }
}

export async function saveSlots(weekStart, slots) {
  await delay(400)
  const myId = MOCK_USER_IDS[getMockRole()]
  if (!PARTICIPANTS.some((p) => p.id === myId)) throw new Error('Вы не состоите в команде')
  saved[`${myId}|${weekStart}`] = [...slots]
}
