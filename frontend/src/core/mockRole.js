// Только для разработки на заглушках: позволяет «войти» под разными ролями
// и пользователями, чтобы проверить, как страницы выглядят для каждого.
const KEY = 'mock_role'

export const MOCK_ROLES = [
  { value: 'organizer', label: 'Организатор' },
  { value: 'curator', label: 'Куратор' },
  { value: 'teamlead', label: 'Тимлид (Иванов А.)' },
  { value: 'student', label: 'Студент 1 (Петрова М.)' },
  { value: 'student2', label: 'Студент 2 (Козлов Д.)' },
  { value: 'none', label: 'Без команды' },
]

// Какой именно тестовый пользователь выбран (student2 отличается от student)
export const getMockUser = () => localStorage.getItem(KEY) || 'organizer'

// Роль для проверки доступа: оба студента — просто «student»
export const getMockRole = () => {
  const user = getMockUser()
  return user === 'student2' ? 'student' : user
}

export const setMockRole = (role) => localStorage.setItem(KEY, role)
