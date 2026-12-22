import { getMockUser } from '@/core/mockRole'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

export const CURATORS = [
  { id: 10, full_name: 'Смирнова Е.' },
  { id: 11, full_name: 'Орлов П.' },
]

// id тестовых пользователей по ролям (используются и в других заглушках)
export const MOCK_USER_IDS = { organizer: 6, curator: 10, teamlead: 1, student: 2, student2: 3, none: 5 }

const NAMES = {
  organizer: 'Организатор О.',
  curator: 'Смирнова Е.', // id 10: куратор проекта «Планировщик»
  teamlead: 'Иванов А.',
  student: 'Петрова М.',
  student2: 'Козлов Д.',
  none: 'Новиков Н.',
}

const ROLE_NAMES = { organizer: 'Организатор', curator: 'Куратор', student: 'Студент' }

// Формат такой же, как у настоящего GET /users/me
export async function getMe() {
  await delay(200)
  const key = getMockUser()
  const role = key === 'organizer' || key === 'curator' ? key : 'student'
  const [last_name, first_name] = NAMES[key].split(' ')
  return {
    id: MOCK_USER_IDS[key],
    login: key,
    last_name,
    first_name,
    role,
    role_name: ROLE_NAMES[role],
  }
}

export async function getCurators() {
  await delay(300)
  return CURATORS
}