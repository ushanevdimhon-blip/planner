import { getCurators } from '@/modules/users/api'

// Список кураторов; если недоступен, страница всё равно работает
export async function loadCurators() {
  try {
    return await getCurators()
  } catch {
    return []
  }
}

// Имя куратора проекта: бэкенд может прислать объект curator или только curator_id
export function curatorOf(project, curators = []) {
  const c = project?.curator
  if (c) return c.full_name || [c.last_name, c.first_name].filter(Boolean).join(' ') || `Куратор №${c.id}`
  if (project?.curator_id) {
    const found = curators.find((x) => x.id === project.curator_id)
    return found ? found.full_name : `Куратор №${project.curator_id}`
  }
  return null
}
