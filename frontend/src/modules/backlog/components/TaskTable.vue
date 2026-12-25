<script setup>
import { ref, watch, inject } from 'vue'
import { getTask } from '../api'

const props = defineProps({
  tasks: {
    type: Array,
    default: () => []
  },
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['update:modelValue'])

const canMove = inject('canMoveTasks', ref(false))
const details = ref({})

const priorities = {
  low: 'Низкий',
  medium: 'Средний',
  high: 'Высокий'
}

const statuses = {
  new: 'Новая',
  planned: 'Запланировано',
  in_progress: 'В работе',
  review: 'На проверке',
  done: 'Выполнена',
  closed: 'Закрыта'
}

// Получение даты начала и sprint_id
watch(
  () => props.tasks,
  async (tasks, _, onCleanup) => {
    let active = true
    onCleanup(() => { active = false })

    details.value = {}

    await Promise.all(
      tasks.map(async task => {
        try {
          const data = await getTask(task.id)

          if (active) {
            details.value[task.id] = data
          }
        } catch {
          if (active) {
            details.value[task.id] = null
          }
        }
      })
    )
  },
  { immediate: true }
)

function canSelect(task) {
  const detail = details.value[task.id]

  return (
    canMove.value &&
    !!detail &&
    detail.sprint_id == null &&
    !['done', 'closed'].includes(detail.status)
  )
}

function formatDate(value) {
  if (!value) return '—'

  const parts = value.split('-')

  return parts.length === 3
    ? `${parts[2]}.${parts[1]}.${parts[0]}`
    : value
}

function formatAssignee(user) {
  if (!user) return 'Не назначен'

  return [
    user.last_name,
    user.first_name,
    user.middle_name
  ].filter(Boolean).join(' ')
}

function toggleTask(id, checked) {
  emit(
    'update:modelValue',
    checked
      ? [...new Set([...props.modelValue, id])]
      : props.modelValue.filter(item => item !== id)
  )
}
</script>

<template>
  <div v-if="tasks.length" class="table-wrapper">

    <table class="tasks-table">

      <thead>
        <tr>
          <th v-if="canMove"></th>
          <th>Название</th>
          <th>Ответственный</th>
          <th>Дата начала</th>
          <th>Дедлайн</th>
          <th>Приоритет</th>
          <th>Статус</th>
          <th>Теги</th>
        </tr>
      </thead>

      <tbody>
        <tr v-for="task in tasks" :key="task.id">

          <td v-if="canMove" class="checkbox-cell">
            <input
              type="checkbox"
              :aria-label="`Выбрать ${task.name}`"
              :checked="modelValue.includes(task.id)"
              :disabled="!canSelect(task)"
              @change="toggleTask(
                task.id,
                $event.target.checked
              )"
            />
          </td>

          <td class="task-name">

            <RouterLink
              :to="{
                name: 'task-card',
                params: {
                  id: $route.params.id,
                  taskId: task.id
                }
              }"
              class="task-link"
            >
              {{ task.name }}
            </RouterLink>

            <span
              v-if="details[task.id]?.sprint_id != null"
              class="sprint-badge"
            >
              В спринте
            </span>

          </td>

          <td>
            {{ formatAssignee(task.assignee) }}
          </td>

          <td>
            {{
              !(task.id in details)
                ? 'Загрузка...'
                : details[task.id]
                  ? formatDate(details[task.id].start_date)
                  : 'Не загружено'
            }}
          </td>

          <td>
            {{ formatDate(task.deadline) }}
          </td>

          <td>
            <span
              class="priority"
              :class="`priority--${task.priority}`"
            >
              {{ priorities[task.priority] || task.priority }}
            </span>
          </td>

          <td>
            {{ statuses[task.status] || task.status }}
          </td>

          <td>{{ task.tags || '—' }}</td>

        </tr>
      </tbody>

    </table>

  </div>

  <p v-else class="empty">
    В большой задаче пока нет задач.
  </p>
</template>

<style scoped>
.table-wrapper {
  overflow-x: auto;
}

.tasks-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.tasks-table th,
.tasks-table td {
  padding: 12px;
  border-bottom: 1px solid #ddd;
  text-align: left;
}

.tasks-table th {
  background: #f0eee8;
  color: #536B43;
}

.tasks-table tbody tr:hover {
  background: #f7f8f4;
}

.checkbox-cell {
  width: 30px;
}

.checkbox-cell input {
  accent-color: #536B43;
  cursor: pointer;
}

.checkbox-cell input:disabled {
  cursor: not-allowed;
}

.task-name {
  font-weight: 500;
}

.task-link {
  color: #536B43;
  text-decoration: none;
  font-weight: 600;
}

.task-link:hover {
  text-decoration: underline;
}

.sprint-badge {
  display: block;
  width: fit-content;
  margin-top: 5px;
  padding: 3px 7px;
  background: #e4f2e6;
  color: #387847;
  border-radius: 4px;
  font-size: 11px;
}

.priority {
  padding: 4px 8px;
  border-radius: 4px;
  white-space: nowrap;
  background: #eee;
}

.priority--low {
  color: #387847;
  background: #e4f2e6;
}

.priority--medium {
  color: #87651b;
  background: #fff1cd;
}

.priority--high {
  color: #a75220;
  background: #ffe4d2;
}

.empty {
  color: #888;
  padding: 15px;
  font-size: 14px;
}
</style>