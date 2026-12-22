<script setup>
defineProps({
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

const priorities = {
  low: 'Низкий',
  medium: 'Средний',
  high: 'Высокий',
  critical: 'Критический'
}

const statuses = {
  new: 'Новая',
  planned: 'Запланировано',
  in_progress: 'В работе',
  review: 'На проверке',
  done: 'Выполнена',
  closed: 'Закрыта'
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

function toggleTask(id, checked, selected) {
  emit(
    'update:modelValue',
    checked
      ? [...new Set([...selected, id])]
      : selected.filter(item => item !== id)
  )
}
</script>

<template>
  <div v-if="tasks.length" class="table-wrapper">
    <table class="tasks-table">
      <thead>
        <tr>
          <th></th>
          <th>Название</th>
          <th>Ответственный</th>
          <th>Срок</th>
          <th>Приоритет</th>
          <th>Статус</th>
          <th>Теги</th>
        </tr>
      </thead>

      <tbody>
        <tr v-for="task in tasks" :key="task.id">
          <td class="checkbox-cell">
            <input
              type="checkbox"
              :aria-label="`Выбрать ${task.name}`"
              :checked="modelValue.includes(task.id)"
              @change="toggleTask(
                task.id,
                $event.target.checked,
                modelValue
              )"
            />
          </td>

          <td class="task-name">
            {{ task.name }}
          </td>

          <td>{{ formatAssignee(task.assignee) }}</td>

          <td>{{ formatDate(task.deadline) }}</td>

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

.task-name {
  font-weight: 500;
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

.priority--critical {
  color: #b52e2e;
  background: #fce0e0;
}

.empty {
  color: #888;
  padding: 15px;
  font-size: 14px;
}
</style>