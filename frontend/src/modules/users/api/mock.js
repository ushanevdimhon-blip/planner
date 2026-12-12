import { getMockRole } from '@/core/mockRole'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

export const CURATORS = [
  { id: 10, full_name: 'Смирнова Е.' },
  { id: 11, full_name: 'Орлов П.' },
]

const NAMES = {
  organizer: 'Организатор О.',
  curator: 'Смирнова Е.', // id 10: куратор проекта «Планировщик»
  teamlead: 'Иванов А.',
  student: 'Петрова М.',
  none: 'Новиков Н.',
}

export async function getMe() {
  await delay(200)
  const role = getMockRole()
  return {
    id: role === 'curator' ? 10 : 1,
    full_name: NAMES[role],
    system_role: role === 'organizer' || role === 'curator' ? role : 'user',
  }
}

export async function getCurators() {
  await delay(300)
  return CURATORS
}
