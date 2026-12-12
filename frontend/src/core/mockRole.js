// Только для разработки на заглушках: позволяет «войти» под разными ролями,
// чтобы проверить, как страницы выглядят для каждой из них.
const KEY = 'mock_role'

export const MOCK_ROLES = [
  { value: 'organizer', label: 'Организатор' },
  { value: 'curator', label: 'Куратор' },
  { value: 'teamlead', label: 'Тимлид' },
  { value: 'student', label: 'Студент' },
  { value: 'none', label: 'Без команды' },
]

export const getMockRole = () => localStorage.getItem(KEY) || 'organizer'
export const setMockRole = (role) => localStorage.setItem(KEY, role)
