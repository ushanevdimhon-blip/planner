import { getMe } from '@/modules/users/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

// Текущий пользователь: если ещё не загружен (страница открылась раньше шапки), загружаем.
export async function ensureUser() {
  const auth = useAuthStore()
  if (!auth.user) auth.setUser(await getMe())
  return auth.user
}

// Роль пользователя в проекте. Если бэкенд присылает my_role, берём её.
// Иначе определяем сами: Организатор — во всех проектах, Куратор — в своих.
export function roleInProject(project, user) {
  if (!project) return null
  if (project.my_role) return project.my_role
  if (user?.role === 'organizer') return 'organizer'
  const curatorId = project.curator?.id ?? project.curator_id
  if (user?.role === 'curator' && curatorId === user.id) return 'curator'
  return null
}
