import { getMockRole } from '@/core/mockRole'
import { CURATORS } from '@/modules/users/api/mock'

const delay = (ms) => new Promise((r) => setTimeout(r, ms))

// Данные живут в памяти: после перезагрузки страницы сбрасываются.
let nextId = 4
const projects = [
  {
    id: 1,
    name: 'Планировщик',
    goal: 'Создать веб-систему планирования проектной практики',
    description: 'Планирование спринтов, канбан-доска и протоколы встреч для студенческих команд.',
    start_date: '2026-09-01',
    end_date: '2026-12-20',
    curator: CURATORS[0],
  },
  {
    id: 2,
    name: 'Учёт оборудования',
    goal: 'Автоматизировать учёт лабораторного оборудования',
    description: 'Каталог, выдача и возврат оборудования.',
    start_date: '2026-09-15',
    end_date: '2027-01-15',
    curator: CURATORS[1],
  },
  {
    id: 3,
    name: 'Мобильное приложение кампуса',
    goal: 'Сделать приложение с расписанием и картой кампуса',
    description: '',
    start_date: '2026-10-01',
    end_date: '2027-02-01',
    curator: null, // куратор ещё не назначен
  },
]

const teams = [
  { id: 1, project_id: 1, name: 'Команда 1', member_count: 3, member_limit: 5 },
  { id: 2, project_id: 1, name: 'Команда 2', member_count: 5, member_limit: 5 },
  { id: 3, project_id: 2, name: 'Команда 1', member_count: 2, member_limit: 4 },
]

// Какие проекты видит текущая (тестовая) роль
function visible(role) {
  if (role === 'organizer') return projects
  if (role === 'curator') return projects.filter((p) => p.curator?.id === 10)
  if (role === 'teamlead' || role === 'student') return projects.filter((p) => p.id === 1)
  return []
}

// Бэкенд отдаёт роль пользователя в этом проекте и его команду
function withRole(p, role) {
  const inTeam = role === 'teamlead' || role === 'student'
  return { ...p, my_role: role === 'none' ? null : role, my_team_id: inTeam ? 1 : null }
}

export async function getProjects() {
  await delay(400)
  const role = getMockRole()
  return visible(role).map((p) => withRole(p, role))
}

export async function getProject(id) {
  await delay(300)
  const role = getMockRole()
  const p = visible(role).find((x) => x.id === Number(id))
  if (!p) throw new Error('Проект не найден или нет доступа')
  return withRole(p, role)
}

export async function createProject(data) {
  await delay(500)
  const p = {
    id: nextId++,
    name: data.name,
    goal: data.goal,
    description: data.description,
    start_date: data.start_date,
    end_date: data.end_date,
    curator: CURATORS.find((c) => c.id === data.curator_id) || null,
  }
  projects.push(p)
  return withRole(p, 'organizer')
}

export async function updateProject(id, data) {
  await delay(500)
  const p = projects.find((x) => x.id === Number(id))
  if (!p) throw new Error('Проект не найден')
  Object.assign(p, {
    name: data.name,
    goal: data.goal,
    description: data.description,
    start_date: data.start_date,
    end_date: data.end_date,
    curator: CURATORS.find((c) => c.id === data.curator_id) || null,
  })
  return withRole(p, 'organizer')
}

export async function getProjectTeams(id) {
  await delay(400)
  const role = getMockRole()
  if (role !== 'organizer' && role !== 'curator') throw new Error('Нет доступа')
  if (!visible(role).some((p) => p.id === Number(id))) throw new Error('Проект не найден или нет доступа')
  return teams.filter((t) => t.project_id === Number(id))
}

// Удаление на заглушках: убираем из массивов в памяти
export async function deleteProject(id) {
  await delay(300)
  const i = projects.findIndex((p) => p.id === Number(id))
  if (i < 0) throw Object.assign(new Error('Проект не найден'), { status: 404 })
  projects.splice(i, 1)
  for (let j = teams.length - 1; j >= 0; j--) if (teams[j].project_id === Number(id)) teams.splice(j, 1)
}

export async function deleteTeam(id) {
  await delay(300)
  const i = teams.findIndex((t) => t.id === Number(id))
  if (i < 0) throw Object.assign(new Error('Команда не найдена'), { status: 404 })
  teams.splice(i, 1)
}
