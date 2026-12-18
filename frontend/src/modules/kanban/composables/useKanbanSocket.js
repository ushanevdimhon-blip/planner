import { ref, onMounted, onUnmounted } from 'vue'
import { createSocket } from '@/core/ws'
import { USE_MOCK } from '@/core/config'
import { api } from '../api'
import { channel } from '../api/mock'

// Доска команды: загрузка, события из комнаты команды, оптимистичное перемещение.
export function useKanbanSocket(teamId) {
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

  let socket = null
  const onMock = ({ data }) => data.teamId === String(teamId) && apply(data)

  onMounted(async () => {
    if (USE_MOCK) channel.addEventListener('message', onMock)
    else {
      socket = createSocket(`/ws/teams/${teamId}`, {
        onMessage: apply,
        onOpen: (reconnected) => reconnected && reload(), // пока не было связи, события пропущены
        onStatus: (s) => (online.value = s === 'online'),
      })
    }
    // участники и настройки необязательны: без них доска всё равно открывается
    api.getMembers(teamId).then((m) => (members.value = m)).catch(() => {})
    api.getSettings(teamId).then((s) => (fields.value = s.fields)).catch(() => {})
    await reload()
    loading.value = false
  })

  onUnmounted(() => {
    socket?.close()
    channel.removeEventListener('message', onMock)
  })

  return { sprint, tasks, fields, members, loading, error, online, pending, move, run }
}
