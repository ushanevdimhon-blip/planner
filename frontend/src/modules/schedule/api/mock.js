import { getMockUser } from '@/core/mockRole'
import { MOCK_USER_IDS } from '@/modules/users/api/mock'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

// Только те, кого можно «сыграть» в переключателе ролей, поэтому менять расписание может каждый.
const PARTICIPANTS = [
  { id: 10, full_name: 'Смирнова Е.', role: 'curator' },
  { id: 1, full_name: 'Иванов А.', role: 'student' },
  { id: 2, full_name: 'Петрова М.', role: 'student' },
  { id: 3, full_name: 'Козлов Д.', role: 'student' },
]

// Отмеченное время хранится в браузере (localStorage), поэтому не пропадает при смене роли
// и перезагрузке страницы. Очистить: localStorage.removeItem('mock_schedule') в консоли.
const STORE_KEY = 'mock_schedule'

function load() {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY)) || {}
  } catch {
    return {}
  }
}

function persist(data) {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(data))
  } catch {
    // хранилище недоступно: просто не сохраняем
  }
}

export async function getSchedule(weekStart) {
  await delay(300)
  if (getMockUser() === 'none') return { week_start: weekStart, participants: [], slots: {} }
  const data = load()
  const slots = {}
  for (const p of PARTICIPANTS) slots[p.id] = data[`${p.id}|${weekStart}`] ?? []
  return { week_start: weekStart, participants: PARTICIPANTS, slots }
}

export async function saveSlots(weekStart, slots) {
  await delay(300)
  const myId = MOCK_USER_IDS[getMockUser()]
  if (!PARTICIPANTS.some((p) => p.id === myId)) throw new Error('Вы не состоите в команде')
  const data = load()
  data[`${myId}|${weekStart}`] = [...slots]
  persist(data)
}
