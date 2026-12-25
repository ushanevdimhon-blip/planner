import { reactive } from 'vue'
import { notify } from '@/modules/notifications/api/mock'

// Заглушки. Данные лежат в localStorage, а вкладки общаются через BroadcastChannel,
// поэтому обновление «в реальном времени» можно проверить в двух вкладках.
export const channel = new BroadcastChannel('kanban-mock')
export const mockOptions = reactive({ failNext: false })

const wait = () => new Promise((r) => setTimeout(r, 250))
const key = (teamId) => `mock_kanban_${teamId}`

const task = (id, name, status, assignee_id, deadline, tags, priority = 'medium') =>
  ({ id, name, status, assignee_id, deadline, tags, priority, sprint_id: status === 'new' ? null : 1 })

const initial = () => ({
  sprint: { id: 1, name: 'Спринт 1', start_date: '2026-12-14', end_date: '2026-12-27' },
  fields: ['assignee', 'tags'],
  tasks: [
    task(1, 'Макет страницы входа', 'done', 2, '2026-12-16', 'дизайн'),
    task(2, 'Сверстать канбан-доску', 'in_progress', 1, '2026-12-20', 'frontend', 'high'),
    task(3, 'API спринтов', 'planned', 3, '2026-12-23', 'backend,api'),
    task(4, 'Проверить права доступа', 'in_review', 2, '2026-12-18', 'тесты'),
    task(5, 'Описать запуск проекта', 'planned', null, null, 'документация', 'low'),
    task(6, 'Страница уведомлений', 'new', null, null, 'frontend'),
  ],
})

const load = (teamId) => JSON.parse(localStorage.getItem(key(teamId))) || initial()

function save(teamId, data, event) {
  localStorage.setItem(key(teamId), JSON.stringify(data))
  channel.postMessage({ teamId: String(teamId), ...event })
}

async function change(teamId, fn) {
  await wait()
  if (mockOptions.failNext) {
    mockOptions.failNext = false
    throw new Error('Тестовая ошибка сервера')
  }
  const data = load(teamId)
  const event = fn(data)
  save(teamId, data, event)
  return event
}

export async function getBoard(teamId) {
  await wait()
  const { sprint, tasks } = load(teamId)
  return { sprint, tasks: sprint ? tasks.filter((t) => t.sprint_id === sprint.id) : [] }
}

export const getMembers = async () => [
  { user_id: 1, last_name: 'Иванов', first_name: 'Алексей', role: 'teamlead' },
  { user_id: 2, last_name: 'Петрова', first_name: 'Мария', role: 'student' },
  { user_id: 3, last_name: 'Козлов', first_name: 'Дмитрий', role: 'student' },
]

const MOCK_USER = { 1: 'teamlead', 2: 'student', 3: 'student2' }

export const createTask = async (teamId, data) => {
  const event = await change(teamId, (d) => {
    const created = { id: Date.now(), ...data, sprint_id: d.sprint.id, status: 'planned' }
    d.tasks.push(created)
    return { type: 'task.updated', task: created }
  })
  // Как на бэкенде: ответственному приходит уведомление о назначении
  const user = MOCK_USER[data.assignee_id]
  if (user) notify(user, `Вас назначили ответственным по задаче: «${data.name}»`)
  return event
}

export const moveTask = async (teamId, taskId, status) =>
  (await change(teamId, (d) => {
    const found = d.tasks.find((t) => t.id === taskId)
    found.status = status
    return { type: 'task.updated', task: found }
  })).task

export const removeFromSprint = (teamId, sprintId, taskId) =>
  change(teamId, (d) => {
    Object.assign(d.tasks.find((t) => t.id === taskId), { sprint_id: null, status: 'new' })
    return { type: 'task.removed', task_id: taskId }
  })

// На заглушках новый спринт забирает весь бэклог, чтобы доска не была пустой
function start(d, data) {
  d.sprint = { id: Date.now(), ...data }
  d.tasks.filter((t) => t.status === 'new').forEach((t) => {
    Object.assign(t, { sprint_id: d.sprint.id, status: 'planned' })
  })
}

export const createSprint = (teamId, data) =>
  change(teamId, (d) => {
    start(d, data)
    return { type: 'sprint.changed' }
  })

export const closeSprint = (teamId, sprintId, { move_to }) =>
  change(teamId, (d) => {
    const open = d.tasks.filter((t) => t.sprint_id === sprintId && t.status !== 'done')
    d.sprint = null
    if (move_to === 'next') {
      // как на бэкенде: следующий спринт создаётся сам, на 7 дней
      const from = new Date()
      const to = new Date(Date.now() + 7 * 86400000)
      const iso = (x) => x.toISOString().slice(0, 10)
      start(d, { name: 'Следующий спринт', start_date: iso(from), end_date: iso(to) })
      open.forEach((t) => (t.sprint_id = d.sprint.id))
    } else {
      open.forEach((t) => Object.assign(t, { sprint_id: null, status: 'new' }))
    }
    return { type: 'sprint.changed' }
  })

export async function getSettings(teamId) {
  await wait()
  return { fields: load(teamId).fields }
}

export const saveSettings = (teamId, fields) =>
  change(teamId, (d) => {
    d.fields = fields
    return { type: 'settings.changed', fields }
  })
