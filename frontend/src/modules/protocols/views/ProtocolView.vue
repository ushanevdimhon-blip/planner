<script setup>
import {
  ref,
  reactive,
  computed,
  inject,
  watch
} from 'vue'

import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { ensureUser } from '@/core/roles'

import {
  getProtocol,
  createProtocol,
  updateProtocol,
  createTaskFromDecision
} from '../api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const team = inject('currentTeam', ref(null))
const teamId = computed(() => route.params.id)
const protocolId = computed(() => route.params.protocolId)

const savedId = ref(null)
const loading = ref(true)
const saving = ref(false)
const creatingTask = ref(false)
const error = ref('')
const message = ref('')

const participants = ref([])
const tasks = ref([])
const savedSnapshot = ref('')
const savedParticipantIds = ref('[]')

const members = computed(() => team.value?.members ?? [])

const isTeamlead = computed(() =>
  members.value.some(
    member =>
      Number(member.user_id) === Number(auth.user?.id) &&
      member.role === 'teamlead'
  )
)

const localDateTime = () => {
  const date = new Date()
  const pad = (value) => String(value).padStart(2, '0')

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}

const form = reactive({
  topic: '',
  meeting_date: localDateTime(),
  participant_ids: [],
  current_issues: '',
  conclusions: '',
  decisions: ''
})

const taskForm = reactive({
  decision: '',
  assignee_id: null,
  priority: 'medium'
})

const busy = computed(() =>
  saving.value || creatingTask.value
)

const dirty = computed(() =>
  JSON.stringify(form) !== savedSnapshot.value
)

const decisionList = computed(() =>
  [...new Set(
    form.decisions
      .split('\n')
      .map(text => text.trim())
      .filter(Boolean)
  )]
)

const fullName = (user) => {
  return [
    user?.last_name,
    user?.first_name,
    user?.middle_name
  ].filter(Boolean).join(' ') || 'Пользователь'
}

const formatDate = (value) => {
  if (!value) return '—'

  const date = new Date(value)

  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleString('ru-RU', {
        dateStyle: 'short',
        timeStyle: 'short'
      })
}

const resetForm = () => {
  Object.assign(form, {
    topic: '',
    meeting_date: localDateTime(),
    participant_ids: [],
    current_issues: '',
    conclusions: '',
    decisions: ''
  })

  savedId.value = null
  participants.value = []
  tasks.value = []
  taskForm.decision = ''
  savedSnapshot.value = JSON.stringify(form)
  savedParticipantIds.value = '[]'
}

const fillForm = (data) => {
  savedId.value = data.id

  participants.value = data.participants ?? []
  tasks.value = data.tasks ?? []

  Object.assign(form, {
    topic: data.topic ?? '',
    meeting_date: data.meeting_date?.slice(0, 16) ?? '',
    participant_ids: participants.value.map(
      participant => Number(participant.user_id)
    ),
    current_issues: data.current_issues ?? '',
    conclusions: data.conclusions ?? '',
    decisions: data.decisions ?? ''
  })

  savedSnapshot.value = JSON.stringify(form)
  savedParticipantIds.value = JSON.stringify(form.participant_ids)
}

// Загрузка протокола или пустой формы
watch(
  [teamId, protocolId],
  async ([currentTeamId, id], _, onCleanup) => {
    let active = true

    onCleanup(() => {
      active = false
    })

    loading.value = true
    error.value = ''
    message.value = ''

    resetForm()

    try {
      await ensureUser()

      if (!active) return

      if (!id || id === 'new') {
        if (!isTeamlead.value) {
          error.value = 'Создавать протоколы может только тимлид'
        }

        return
      }

      const data = await getProtocol(id)

      if (!active) return

      if (Number(data.team_id) !== Number(currentTeamId)) {
        throw new Error('Протокол не относится к этой команде')
      }

      fillForm(data)

    } catch (e) {
      if (active) {
        error.value = e.message || 'Не удалось загрузить протокол'
      }
    } finally {
      if (active) loading.value = false
    }
  },
  { immediate: true }
)

// Выбор всех участников
const selectAll = () => {
  form.participant_ids = members.value.map(
    member => Number(member.user_id)
  )
}

const clearParticipants = () => {
  form.participant_ids = []
}

// Сохранение протокола
const saveProtocol = async () => {
  if (!isTeamlead.value || busy.value) return

  error.value = ''
  message.value = ''

  if (!form.topic.trim()) {
    error.value = 'Введите тему собрания'
    return
  }

  if (!form.meeting_date) {
    error.value = 'Укажите дату и время собрания'
    return
  }

  saving.value = true

  try {
    // При первом сохранении создаём протокол
    if (!savedId.value) {
      const created = await createProtocol(teamId.value, {
        topic: form.topic.trim(),
        meeting_date: form.meeting_date,
        participant_ids: form.participant_ids
      })

      savedId.value = created.id

      savedParticipantIds.value = JSON.stringify(
        form.participant_ids
      )
    }

    // Сохраняем содержание протокола
    const payload = {
      topic: form.topic.trim(),
      meeting_date: form.meeting_date,
      current_issues: form.current_issues,
      conclusions: form.conclusions,
      decisions: form.decisions
    }

    if (
      JSON.stringify(form.participant_ids) !==
      savedParticipantIds.value
    ) {
      payload.participant_ids = form.participant_ids
    }

    await updateProtocol(savedId.value, payload)

    const updated = await getProtocol(savedId.value)

    fillForm(updated)

    if (!protocolId.value || protocolId.value === 'new') {
      await router.replace(
        `/teams/${teamId.value}/protocols/${savedId.value}`
      )
    }

    message.value = 'Протокол успешно сохранён'

  } catch (e) {
    error.value = e.message || 'Не удалось сохранить протокол'
  } finally {
    saving.value = false
  }
}

// Название задачи на основе решения
const taskName = (decision) =>
  decision.trim().slice(0, 200)

// Поиск задачи с таким же названием
const existingTask = (decision) =>
  tasks.value.find(
    task => task.name === taskName(decision)
  )

// Открытие формы создания задачи
const openTaskForm = (decision) => {
  if (!isTeamlead.value || busy.value) return

  error.value = ''
  message.value = ''

  if (!savedId.value || dirty.value) {
    error.value = 'Сначала сохраните протокол'
    return
  }

  taskForm.decision = decision
  taskForm.assignee_id = null
  taskForm.priority = 'medium'
}

const cancelTask = () => {
  taskForm.decision = ''
}

// Создание реальной задачи в бэклоге
const submitTask = async () => {
  if (!isTeamlead.value || busy.value) return

  error.value = ''
  message.value = ''

  if (!savedId.value || dirty.value) {
    error.value = 'Сначала сохраните протокол'
    return
  }

  if (!taskForm.decision.trim()) {
    error.value = 'Введите решение'
    return
  }

  if (!taskForm.assignee_id) {
    error.value = 'Выберите исполнителя задачи'
    return
  }

  if (existingTask(taskForm.decision)) {
    error.value = 'Задача с таким названием уже существует'
    return
  }

  creatingTask.value = true

  try {
    const task = await createTaskFromDecision(
      savedId.value,
      {
        name: taskName(taskForm.decision),
        description: taskForm.decision,
        assignee_id: Number(taskForm.assignee_id),
        priority: taskForm.priority
      }
    )

    tasks.value.push(task)
    taskForm.decision = ''

    message.value = `Задача «${task.name}» создана`

  } catch (e) {
    error.value = e.message || 'Не удалось создать задачу'
  } finally {
    creatingTask.value = false
  }
}

const assigneeName = (id) => {
  const member = members.value.find(
    item => Number(item.user_id) === Number(id)
  )

  return member ? fullName(member) : 'Не назначен'
}
</script>

<template>
  <div class="protocol-page">

    <div class="top-bar">
      <RouterLink
        :to="`/teams/${teamId}/protocols`"
        class="ui-btn ui-btn--secondary"
      >
        ← Назад
      </RouterLink>

      <button
        v-if="isTeamlead && !loading && (savedId || !protocolId || protocolId === 'new')"
        class="ui-btn"
        :disabled="busy"
        @click="saveProtocol"
      >
        {{ saving ? 'Сохраняем...' : 'Сохранить' }}
      </button>
    </div>

    <p v-if="loading" class="ui-muted">
      Загрузка...
    </p>

    <p v-if="error" class="error">
      {{ error }}
    </p>

    <p v-if="message" class="success">
      {{ message }}
    </p>

    <template
      v-if="!loading && (savedId || (isTeamlead && (!protocolId || protocolId === 'new')))"
    >

      <h2 class="protocol-title">
        {{ savedId ? 'Протокол собрания' : 'Создание протокола' }}
      </h2>

      <fieldset :disabled="!isTeamlead || busy">

        <div class="form-grid">

          <label class="field">
            <span>Тема собрания</span>

            <input
              v-model="form.topic"
              type="text"
              maxlength="200"
              placeholder="Введите тему собрания"
            />
          </label>

          <label class="field">
            <span>Дата и время собрания</span>

            <input
              v-model="form.meeting_date"
              type="datetime-local"
            />
          </label>

        </div>

        <!-- Участники собрания -->
        <section class="section">

          <div class="section-header">
            <h3>Участники собрания</h3>

            <div v-if="isTeamlead" class="small-actions">

              <button
                type="button"
                class="ui-btn ui-btn--secondary"
                @click="selectAll"
              >
                Выбрать всех
              </button>

              <button
                type="button"
                class="ui-btn ui-btn--secondary"
                @click="clearParticipants"
              >
                Снять выбор
              </button>

            </div>
          </div>

          <div v-if="isTeamlead" class="members-list">

            <label
              v-for="member in members"
              :key="member.user_id"
              class="member-row"
            >
              <input
                v-model="form.participant_ids"
                type="checkbox"
                :value="Number(member.user_id)"
              />

              <span>{{ fullName(member) }}</span>

              <span
                v-if="member.role === 'teamlead'"
                class="role-badge"
              >
                Тимлид
              </span>

            </label>

            <p v-if="!members.length" class="ui-muted">
              В команде пока нет участников
            </p>

          </div>

          <div v-else class="members-list">

            <p
              v-for="participant in participants"
              :key="participant.user_id"
              class="participant-name"
            >
              {{ fullName(participant) }}
            </p>

            <p v-if="!participants.length" class="ui-muted">
              Участники не указаны
            </p>

          </div>

        </section>

        <!-- Содержание протокола -->
        <section class="section">

          <label class="field">
            <span>Текущие вопросы</span>

            <textarea
              v-model="form.current_issues"
              rows="4"
              placeholder="Какие вопросы обсуждались на собрании?"
            ></textarea>
          </label>

          <label class="field">
            <span>Выводы</span>

            <textarea
              v-model="form.conclusions"
              rows="4"
              placeholder="Укажите основные выводы"
            ></textarea>
          </label>

          <label class="field">
            <span>Решения</span>

            <textarea
              v-model="form.decisions"
              rows="5"
              placeholder="Каждое решение с новой строки"
            ></textarea>
          </label>

        </section>

      </fieldset>

      <!-- Решения и задачи -->
      <section class="section">

        <h3>Фиксация решений и задачи из протокола</h3>

        <p
          v-if="isTeamlead && (!savedId || dirty)"
          class="ui-muted"
        >
          Сохраните протокол, чтобы создавать задачи из решений.
        </p>

        <div v-if="decisionList.length" class="table-wrapper">

          <table class="ui-table">
            <thead>
              <tr>
                <th>Решение</th>
                <th>Задача в бэклоге</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="decision in decisionList"
                :key="decision"
              >

                <td>{{ decision }}</td>

                <td class="task-cell">

                  <RouterLink
                    v-if="existingTask(decision)"
                    :to="`/teams/${teamId}/tasks/${existingTask(decision).id}`"
                    class="task-link"
                  >
                    Открыть задачу ✓
                  </RouterLink>

                  <button
                    v-else-if="isTeamlead"
                    class="ui-btn ui-btn--secondary"
                    :disabled="busy || !savedId || dirty"
                    @click="openTaskForm(decision)"
                  >
                    Создать задачу
                  </button>

                  <span v-else class="ui-muted">—</span>

                </td>

              </tr>
            </tbody>
          </table>

        </div>

        <div v-else class="ui-empty">
          Решения пока не добавлены
        </div>

      </section>

      <!-- Форма создания задачи -->
      <section
        v-if="isTeamlead && taskForm.decision"
        class="task-form"
      >

        <h3>Создание задачи из протокола</h3>

        <p class="decision-text">
          {{ taskForm.decision }}
        </p>

        <label class="field">
          <span>Ответственный</span>

          <select
            v-model="taskForm.assignee_id"
            :disabled="busy"
          >

            <option :value="null" disabled>
              Выберите исполнителя
            </option>

            <option
              v-for="member in members"
              :key="member.user_id"
              :value="Number(member.user_id)"
            >
              {{ fullName(member) }}
            </option>

          </select>
        </label>

        <label class="field">
          <span>Приоритет</span>

          <select
            v-model="taskForm.priority"
            :disabled="busy"
          >
            <option value="low">Низкий</option>
            <option value="medium">Средний</option>
            <option value="high">Высокий</option>
          </select>

        </label>

        <div class="actions">

          <button
            class="ui-btn ui-btn--secondary"
            :disabled="busy"
            @click="cancelTask"
          >
            Отмена
          </button>

          <button
            class="ui-btn"
            :disabled="busy || dirty"
            @click="submitTask"
          >
            {{ creatingTask ? 'Создаём...' : 'Создать задачу' }}
          </button>

        </div>

      </section>

      <!-- Созданные задачи -->
      <section v-if="savedId" class="section">

        <h3>
          Созданные задачи ({{ tasks.length }})
        </h3>

        <div v-if="tasks.length" class="table-wrapper">

          <table class="ui-table">
            <thead>
              <tr>
                <th>Название</th>
                <th>Ответственный</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="task in tasks"
                :key="task.id"
              >

                <td>
                  <RouterLink
                    :to="`/teams/${teamId}/tasks/${task.id}`"
                  >
                    {{ task.name }}
                  </RouterLink>
                </td>

                <td>
                  {{ assigneeName(task.assignee_id) }}
                </td>

              </tr>
            </tbody>
          </table>

        </div>

        <div v-else class="ui-empty">
          Из этого протокола пока не создано ни одной задачи.
        </div>

      </section>

    </template>

  </div>
</template>

<style scoped>
.protocol-page {
  padding: 10px 0;
  color: #333;
}

.top-bar,
.section-header,
.small-actions,
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.top-bar,
.section-header {
  justify-content: space-between;
}

.top-bar {
  margin-bottom: 24px;
}

.protocol-title {
  color: #536B43;
  font-size: 22px;
  margin: 0 0 24px;
}

fieldset {
  border: none;
  padding: 0;
  margin: 0;
  min-width: 0;
}

.form-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 20px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
  font-size: 14px;
  font-weight: 500;
}

input:not([type="checkbox"]),
textarea,
select {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 12px;
  border: 1px solid #ccc;
  border-radius: 5px;
  background: #fff;
  color: #333;
  font-family: inherit;
  font-size: 14px;
}

input:focus,
textarea:focus,
select:focus {
  outline: none;
  border-color: #6FBF3E;
}

input:disabled,
textarea:disabled,
select:disabled {
  opacity: 1;
  background: #f7f7f7;
  color: #555;
}

textarea {
  min-height: 80px;
  resize: vertical;
}

.section {
  margin-top: 24px;
  margin-bottom: 24px;
}

.section h3,
.task-form h3 {
  color: #536B43;
  font-size: 16px;
  margin: 0 0 14px;
}

.members-list {
  border: 1px solid #ddd;
  border-radius: 6px;
  padding: 8px 16px;
}

.member-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #eee;
  font-size: 14px;
  cursor: pointer;
}

.member-row:last-child {
  border-bottom: none;
}

input[type="checkbox"] {
  width: 16px;
  height: 16px;
  accent-color: #536B43;
}

.role-badge {
  background: #e8f0df;
  color: #536B43;
  border-radius: 4px;
  padding: 4px 8px;
  font-size: 12px;
}

.participant-name {
  font-size: 14px;
}

.table-wrapper {
  overflow-x: auto;
}

.task-cell {
  width: 250px;
}

.task-link {
  color: #2e7d32;
  font-weight: 600;
}

.task-form {
  padding: 20px;
  margin: 24px 0;
  background: #F5EBDD;
  border: 1px solid #d5cfbf;
  border-radius: 8px;
}

.decision-text {
  color: #555;
  margin-bottom: 20px;
  overflow-wrap: anywhere;
}

.actions {
  justify-content: flex-end;
}

.error,
.success {
  padding: 12px 16px;
  border-radius: 5px;
  font-size: 14px;
  margin-bottom: 20px;
}

.error {
  color: #b3261e;
  background: #fce8e6;
  border: 1px solid #efb6b2;
}

.success {
  color: #2e7d32;
  background: #e8f5e9;
  border: 1px solid #b8d9ba;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

@media (max-width: 700px) {
  .form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>