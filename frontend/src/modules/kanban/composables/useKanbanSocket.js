import { ref, onMounted, onUnmounted } from 'vue'
import { connect, subscribe, unsubscribe, on } from '@/core/ws'
import { USE_MOCK } from '@/core/config'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { api } from '../api'
import { channel } from '../api/mock'

// Доска команды: загрузка, события из комнаты команды, оптимистичное перемещение.
export function useKanbanSocket(teamId) {
  const auth = useAuthStore()
  const sprint = ref(null)
  const tasks = ref([])
  const fields = ref(['assignee', 'tags'])
  const members = ref([])
  const loading = ref(true)
  const error = ref('')
  const online = ref(true)
  const pending = ref(new Set()) // карточки, по которым ждём ответа сервера

  async function reload() {
    try {
      const board = await api.getBoard(teamId)
      sprint.value = board.sprint
      tasks.value = board.tasks
    } catch (e) {
      error.value = e.message
    }
  }

  // Замена по id: повторное событие не создаёт дубль карточки
  function upsert(task) {
    const i = tasks.value.findIndex((t) => t.id === task.id)
    if (task.sprint_id !== sprint.value?.id) {
      if (i >= 0) tasks.value.splice(i, 1)
    } else if (i >= 0) tasks.value[i] = task
    else tasks.value.push(task)
  }

  function apply(event) {
    if (event.type === 'task.moved') {
      // событие бэкенда: {task, from, to, sprint_id, actor_id}; своё перемещение уже применено на экране
      if (event.actor_id != null && event.actor_id === auth.user?.id) return
      const card = event.task
      upsert({ ...card, status: event.to, assignee_id: card.assignee?.id ?? null, sprint_id: event.sprint_id })
      return
    }
    if (event.type === 'task.updated') upsert(event.task)
    else if (event.type === 'task.removed') tasks.value = tasks.value.filter((t) => t.id !== event.task_id)
    else if (event.type === 'sprint.changed') reload()
    else if (event.type === 'settings.changed') fields.value = event.fields
  }

  async function move(taskId, status) {
    const task = tasks.value.find((t) => t.id === taskId)
    if (!task || task.status === status || pending.value.has(taskId)) return
    const previous = task.status
    error.value = ''
    pending.value.add(taskId)
    upsert({ ...task, status }) // сначала двигаем на экране
    try {
      await api.moveTask(teamId, taskId, status)
    } catch (e) {
      const current = tasks.value.find((t) => t.id === taskId)
      // откатываем, только если карточку за это время не изменил кто-то другой
      if (current?.status === status) upsert({ ...current, status: previous })
      error.value = `Не удалось переместить «${task.name}»: ${e.message}`
    } finally {
      pending.value.delete(taskId)
    }
  }

  // Остальные действия: запрос, затем свежая доска
  async function run(action) {
    error.value = ''
    try {
      await action()
      await reload()
      return true
    } catch (e) {
      error.value = e.message
      return false
    }
  }

  let offs = []
  const onMock = ({ data }) => data.teamId === String(teamId) && apply(data)

  // Бэкенд не шлёт событий о спринтах и переносе из бэклога: обновляем доску при возврате на вкладку
  const onVisible = () => document.visibilityState === 'visible' && reload()

  onMounted(async () => {
    document.addEventListener('visibilitychange', onVisible)
    if (USE_MOCK) channel.addEventListener('message', onMock)
    else {
      // Комната team:{id}; события приходят как {type, data}, общий ws.js отдаёт сюда data
      const room = `team:${teamId}`
      connect()
      subscribe(room)
      offs = [
        on('task.moved', (d) => apply({ type: 'task.moved', ...d })),
        on('task.updated', (d) => apply({ type: 'task.updated', task: d.task ?? d })),
        on('task.removed', (d) => apply({ type: 'task.removed', task_id: d.task_id })),
        on('sprint.changed', () => apply({ type: 'sprint.changed' })),
        on('settings.changed', (d) => apply({ type: 'settings.changed', fields: d.fields })),
        on('open', reload), // после обрыва связи события пропущены: перезагружаем доску
      ]
      offs.push(() => unsubscribe(room))
    }
    // участники и настройки необязательны: без них доска всё равно открывается
    api.getMembers(teamId).then((m) => (members.value = m)).catch(() => {})
    api.getSettings(teamId).then((s) => (fields.value = s.fields)).catch(() => {})
    await reload()
    loading.value = false
  })

  onUnmounted(() => {
    document.removeEventListener('visibilitychange', onVisible)
    offs.forEach((off) => off())
    channel.removeEventListener('message', onMock)
  })

  return { sprint, tasks, fields, members, loading, error, online, pending, move, run }
}
