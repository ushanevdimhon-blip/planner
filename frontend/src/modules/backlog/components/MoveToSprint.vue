<script setup>
import { ref } from 'vue'

import {
  getCurrentSprint,
  getTask,
  moveTasksToSprint
} from '../api'

const props = defineProps({
  teamId: {
    type: [String, Number],
    required: true
  },
  taskIds: {
    type: Array,
    default: () => []
  },
  disabled: Boolean
})

const emit = defineEmits(['moved'])

const sprint = ref(null)
const tasks = ref([])
const selectedIds = ref([])

const opened = ref(false)
const busy = ref(false)
const error = ref('')

async function validateTasks(ids) {
  const details = await Promise.all(
    ids.map(id => getTask(id))
  )

  for (const task of details) {
    if (task.team_id !== Number(props.teamId)) {
      throw new Error('Задача принадлежит другой команде')
    }

    if (['done', 'closed'].includes(task.status)) {
      throw new Error(
        `Задача «${task.name}» уже завершена`
      )
    }

    if (task.sprint_id != null) {
      throw new Error(
        `Задача «${task.name}» уже находится в спринте`
      )
    }
  }

  return details
}

async function openDialog() {
  if (busy.value || !props.taskIds.length) return

  opened.value = true
  busy.value = true
  error.value = ''
  sprint.value = null
  tasks.value = []

  selectedIds.value = [
    ...new Set(props.taskIds)
  ]

  try {
    try {
      sprint.value = await getCurrentSprint(props.teamId)
    } catch (e) {
      if (e.status === 404) {
        throw new Error(
          'Нет активного спринта. Сначала создайте спринт.'
        )
      }

      throw e
    }

    tasks.value = await validateTasks(selectedIds.value)

  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function confirmMove() {
  if (
    busy.value ||
    !sprint.value ||
    !tasks.value.length
  ) return

  busy.value = true
  error.value = ''

  try {
    // Повторная проверка перед отправкой
    await validateTasks(selectedIds.value)

    await moveTasksToSprint(
      sprint.value.id,
      selectedIds.value
    )

    emit('moved', {
      sprint: sprint.value,
      taskIds: [...selectedIds.value]
    })

    opened.value = false

  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

function formatDate(value) {
  return value
    ? value.split('-').reverse().join('.')
    : '—'
}
</script>

<template>
  <div class="move-section">

    <button
      type="button"
      class="ui-btn"
      :disabled="disabled || !taskIds.length || busy"
      @click="openDialog"
    >
      Перенести в спринт
    </button>

    <Teleport to="body">

      <div
        v-if="opened"
        class="modal-overlay"
        @click.self="!busy && (opened = false)"
      >

        <div
          class="modal"
          role="dialog"
          aria-modal="true"
          aria-labelledby="move-sprint-title"
        >

          <h2 id="move-sprint-title">
            Перенос в спринт
          </h2>

          <p v-if="busy">
            Выполняется запрос...
          </p>

          <template v-if="sprint">

            <div class="sprint-info">
              <strong>{{ sprint.name }}</strong>
              <p>
                {{ formatDate(sprint.start_date) }}
                —
                {{ formatDate(sprint.end_date) }}
              </p>
            </div>

            <template v-if="tasks.length">
              <p>
                Выбрано задач: {{ tasks.length }}
              </p>

              <ul>
                <li v-for="task in tasks" :key="task.id">
                  {{ task.name }}
                </li>
              </ul>
            </template>

          </template>

          <p v-if="error" class="ui-error">
            {{ error }}
          </p>

          <div class="actions">

            <button
              type="button"
              class="ui-btn ui-btn--secondary"
              :disabled="busy"
              @click="opened = false"
            >
              Отмена
            </button>

            <button
              type="button"
              class="ui-btn"
              :disabled="busy || !sprint || !tasks.length"
              @click="confirmMove"
            >
              Подтвердить перенос
            </button>

          </div>

        </div>

      </div>

    </Teleport>

  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  z-index: 1000;
}

.modal {
  width: 100%;
  max-width: 500px;
  max-height: 85vh;
  overflow-y: auto;
  box-sizing: border-box;
  background: #fff;
  border-radius: 8px;
  padding: 25px;
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
}

h2 {
  margin: 0 0 20px;
  color: #536B43;
  font-size: 21px;
}

.sprint-info {
  background: #e9eddf;
  border-radius: 5px;
  padding: 15px;
  margin-bottom: 15px;
}

.sprint-info p {
  margin: 8px 0 0;
  color: #666;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
  flex-wrap: wrap;
}
</style>