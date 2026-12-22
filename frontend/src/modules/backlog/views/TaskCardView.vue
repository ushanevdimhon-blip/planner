<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ensureUser } from '@/core/roles'

import SubtasksList from '../components/SubtasksList.vue'
import TaskLinks from '../components/TaskLinks.vue'
import MoveToSprint from '../components/MoveToSprint.vue'

import {
  useSprintTransferPermission
} from '../sprintPermissions'

import {
  getTask,
  getTeam,
  updateTask,
  toggleSubtask,
  closeTask
} from '../api'

const route = useRoute()

const task = ref(null)
const team = ref(null)
const user = ref(null)

const loading = ref(true)
const busy = ref(false)
const error = ref('')
const message = ref('')
const linkDraft = ref('')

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

// Редактирование — только тимлид
const canEdit = computed(() =>
  team.value?.members?.some(member =>
    member.user_id === user.value?.id &&
    member.role === 'teamlead'
  ) || false
)

// Добавление ссылок и закрытие — ответственный
const isAssignee = computed(() =>
  !!user.value &&
  task.value?.assignee_id === user.value.id
)

const canClose = computed(() =>
  isAssignee.value &&
  !['done', 'closed'].includes(task.value?.status)
)

// Перенос — организатор, куратор или тимлид
const canMove = useSprintTransferPermission(team, user)

const canMoveCurrentTask = computed(() =>
  canMove.value &&
  !!task.value &&
  task.value.sprint_id == null &&
  !['done', 'closed'].includes(task.value.status)
)

const assigneeName = computed(() => {
  const assignee = task.value?.assignee

  if (!assignee) return 'Не назначен'

  return [
    assignee.last_name,
    assignee.first_name,
    assignee.middle_name
  ].filter(Boolean).join(' ')
})

function formatDate(value) {
  if (!value) return '—'

  return value.split('-').reverse().join('.')
}

watch(
  () => [route.params.id, route.params.taskId],

  async ([teamId, taskId], _, onCleanup) => {
    let active = true
    onCleanup(() => { active = false })

    loading.value = true
    error.value = ''
    message.value = ''
    linkDraft.value = ''

    task.value = null
    team.value = null
    user.value = null

    try {
      const currentTask = await getTask(taskId)

      if (currentTask.team_id !== Number(teamId)) {
        throw new Error(
          'Задача не принадлежит этой команде'
        )
      }

      const [currentTeam, currentUser] = await Promise.all([
        getTeam(teamId),
        ensureUser()
      ])

      if (!active) return

      task.value = currentTask
      team.value = currentTeam
      user.value = currentUser

    } catch (e) {
      if (active) {
        error.value = e.message
      }
    } finally {
      if (active) {
        loading.value = false
      }
    }
  },

  { immediate: true }
)

async function changeSubtask(id, checked) {
  if (busy.value || !task.value) return

  const currentTaskId = task.value.id

  busy.value = true
  error.value = ''
  message.value = ''

  try {
    const updated = await toggleSubtask(id, checked)

    if (task.value?.id !== currentTaskId) return

    task.value.subtasks = task.value.subtasks.map(subtask =>
      subtask.id === id ? updated : subtask
    )

  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function addMaterialLink(link) {
  if (busy.value || !isAssignee.value) return

  const currentTaskId = task.value.id

  busy.value = true
  error.value = ''
  message.value = ''

  try {
    const materialLinks = [
      task.value.material_links,
      link
    ].filter(Boolean).join('\n')

    const updated = await updateTask(currentTaskId, {
      material_links: materialLinks
    })

    if (task.value?.id !== currentTaskId) return

    task.value.material_links = updated.material_links
    linkDraft.value = ''

    message.value = 'Ссылка добавлена'

  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function handleCloseTask() {
  if (busy.value || !canClose.value) return

  if (!window.confirm('Закрыть задачу?')) return

  const currentTaskId = task.value.id

  busy.value = true
  error.value = ''
  message.value = ''

  try {
    const updated = await closeTask(currentTaskId)

    if (task.value?.id !== currentTaskId) return

    task.value.status = updated.status

    message.value = 'Задача успешно закрыта'

  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

// Обновление карточки после переноса
async function handleMoved(result) {
  if (
    !task.value ||
    !result.taskIds.includes(task.value.id)
  ) return

  const currentTaskId = task.value.id

  task.value.sprint_id = result.sprint.id

  if (task.value.status === 'new') {
    task.value.status = 'planned'
  }

  message.value =
    `Задача перенесена в спринт «${result.sprint.name}»`

  error.value = ''
  busy.value = true

  try {
    const updated = await getTask(currentTaskId)

    if (task.value?.id === currentTaskId) {
      task.value = updated
    }

  } catch (e) {
    error.value =
      `Перенос выполнен, но не удалось обновить карточку: ${e.message}`
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="task-card">

    <div class="top-row">

      <RouterLink
        :to="`/teams/${route.params.id}/backlog`"
        class="ui-btn ui-btn--secondary"
      >
        ← К бэклогу
      </RouterLink>

      <div
        v-if="task"
        class="top-actions"
      >

        <RouterLink
          v-if="canEdit"
          :to="{
            name: 'task-edit',
            params: { taskId: task.id }
          }"
          class="ui-btn"
        >
          Редактировать
        </RouterLink>

        <MoveToSprint
          v-if="canMoveCurrentTask"
          :team-id="task.team_id"
          :task-ids="[task.id]"
          :disabled="busy"
          @moved="handleMoved"
        />

      </div>

    </div>

    <p v-if="loading">
      Загрузка задачи...
    </p>

    <template v-else-if="task">

      <h1>{{ task.name }}</h1>

      <div class="details-grid">

        <div class="detail">
          <span>Ответственный</span>
          <strong>{{ assigneeName }}</strong>
        </div>

        <div class="detail">
          <span>Статус</span>
          <strong>
            {{ statuses[task.status] || task.status }}
          </strong>
        </div>

        <div class="detail">
          <span>Дата начала</span>
          <strong>{{ formatDate(task.start_date) }}</strong>
        </div>

        <div class="detail">
          <span>Дедлайн</span>
          <strong>{{ formatDate(task.deadline) }}</strong>
        </div>

        <div class="detail">
          <span>Приоритет</span>
          <strong>
            {{ priorities[task.priority] || task.priority }}
          </strong>
        </div>

        <div class="detail">
          <span>Теги</span>
          <strong>{{ task.tags || '—' }}</strong>
        </div>

        <div class="detail">
          <span>Спринт</span>
          <strong>
            {{
              task.sprint_id != null
                ? `Спринт №${task.sprint_id}`
                : 'Не назначен'
            }}
          </strong>
        </div>

      </div>

      <section class="description">

        <h3>Описание</h3>

        <p>
          {{ task.description || 'Описание отсутствует' }}
        </p>

      </section>

      <SubtasksList
        :subtasks="task.subtasks"
        :disabled="busy"
        @toggle="changeSubtask"
      />

      <TaskLinks
        v-model="linkDraft"
        :links="task.material_links"
        :can-edit="isAssignee"
        :disabled="busy"
        @add="addMaterialLink"
      />

      <p v-if="message" class="success">
        {{ message }}
      </p>

      <div class="actions">

        <button
          v-if="canClose"
          type="button"
          class="ui-btn"
          :disabled="busy"
          @click="handleCloseTask"
        >
          Закрыть задачу
        </button>

      </div>

    </template>

    <p v-if="error" class="ui-error">
      {{ error }}
    </p>

  </div>
</template>

<style scoped>
.task-card {
  max-width: 1000px;
  margin: 0 auto;
  padding: 25px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.top-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 25px;
  flex-wrap: wrap;
}

.top-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

h1 {
  font-size: 24px;
  color: #536B43;
  margin: 0 0 20px;
}

.details-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  padding: 20px;
  background: #f5f6f1;
  border-radius: 6px;
}

.detail {
  display: flex;
  flex-direction: column;
  gap: 5px;
  overflow-wrap: anywhere;
}

.detail span {
  color: #888;
  font-size: 13px;
}

.detail strong {
  color: #333;
  font-size: 14px;
}

.description {
  margin-top: 25px;
}

.description h3 {
  color: #536B43;
  font-size: 16px;
}

.description p {
  color: #333;
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 25px;
}

.success {
  color: #2e7d32;
  margin-top: 15px;
}

.ui-error {
  margin-top: 15px;
}

@media (max-width: 600px) {
  .details-grid {
    grid-template-columns: 1fr;
  }
}
</style>