<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ensureUser } from '@/core/roles'

import SubtasksEditor from '../components/SubtasksEditor.vue'

import {
  createTask,
  getTask,
  updateTask,
  getEpic,
  getTeam,
  createSubtask,
  toggleSubtask
} from '../api'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => route.name === 'task-edit')

const teamId = ref(null)
const epicId = ref(null)
const epicName = ref('')
const taskId = ref(null)

const members = ref([])
const subtasks = ref([])

const loading = ref(true)
const saving = ref(false)
const loaded = ref(false)
const error = ref('')

let savedFields = {}

const form = reactive({
  name: '',
  description: '',
  assignee_id: '',
  priority: 'medium',
  tags: '',
  start_date: '',
  deadline: ''
})

function getPayload() {
  return {
    name: form.name.trim(),
    description: form.description.trim() || null,
    assignee_id: Number(form.assignee_id),
    priority: form.priority,
    tags: form.tags.trim() || null,
    start_date: form.start_date || null,
    deadline: form.deadline || null
  }
}

function fillForm(task) {
  form.name = task.name
  form.description = task.description || ''
  form.assignee_id = task.assignee_id ?? ''
  form.priority = task.priority
  form.tags = task.tags || ''
  form.start_date = task.start_date || ''
  form.deadline = task.deadline || ''

  subtasks.value = task.subtasks.map(subtask => ({
    ...subtask,
    key: `saved-${subtask.id}`,
    saved_done: subtask.is_done
  }))

  savedFields = {
    ...getPayload(),
    assignee_id: task.assignee_id
  }
}

onMounted(async () => {
  try {
    if (isEdit.value) {
      const task = await getTask(route.params.taskId)

      taskId.value = task.id
      teamId.value = task.team_id
      epicId.value = task.epic_id

      fillForm(task)

    } else {
      teamId.value = Number(route.params.id)
      epicId.value = Number(route.query.epicId)

      if (
        !Number.isInteger(epicId.value) ||
        epicId.value < 1
      ) {
        throw new Error('Не выбрана большая задача')
      }
    }

    const team = await getTeam(teamId.value)
    members.value = team.members || []

    // Проверка доступа к форме
    const currentUser = await ensureUser()

    const isTeamlead = members.value.some(member =>
      member.user_id === currentUser?.id &&
      member.role === 'teamlead'
    )

    if (!isTeamlead) {
      throw new Error(
        'Создавать и редактировать задачи может только тимлид'
      )
    }

    if (epicId.value) {
      const epic = await getEpic(epicId.value)
      epicName.value = epic.name
    }

    loaded.value = true

  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

function validate() {
  if (!form.name.trim()) {
    return 'Введите название задачи'
  }

  if (form.name.trim().length > 200) {
    return 'Название не должно превышать 200 символов'
  }

  if (!members.value.some(
    member => member.user_id === Number(form.assignee_id)
  )) {
    return 'Выберите одного ответственного из состава команды'
  }

  if (
    form.start_date &&
    form.deadline &&
    form.start_date > form.deadline
  ) {
    return 'Дедлайн не может быть раньше даты начала'
  }

  return ''
}

async function save() {
  if (saving.value || !loaded.value) return

  error.value = validate()

  if (error.value) return

  saving.value = true

  try {
    const payload = getPayload()

    if (!taskId.value) {
      const task = await createTask(teamId.value, {
        ...payload,
        epic_id: epicId.value
      })

      taskId.value = task.id
      savedFields = { ...payload }

    } else {
      // Отправляем только изменённые поля
      const changes = Object.fromEntries(
        Object.entries(payload).filter(
          ([key, value]) => value !== savedFields[key]
        )
      )

      if (Object.keys(changes).length) {
        await updateTask(taskId.value, changes)
        savedFields = { ...payload }
      }
    }

    // Сохраняем подзадачи
    for (const subtask of subtasks.value) {

      if (!subtask.id) {
        const created = await createSubtask(taskId.value, {
          name: subtask.name
        })

        subtask.id = created.id
        subtask.saved_done = created.is_done
      }

      if (subtask.is_done !== subtask.saved_done) {
        const updated = await toggleSubtask(
          subtask.id,
          subtask.is_done
        )

        subtask.saved_done = updated.is_done
      }
    }

    await router.push({
      name: 'team-backlog',
      params: { id: teamId.value }
    })

  } catch (e) {
    error.value = taskId.value
      ? `Задача существует. Не все изменения сохранены: ${e.message}`
      : e.message
  } finally {
    saving.value = false
  }
}

function goBack() {
  if (teamId.value) {
    router.push({
      name: 'team-backlog',
      params: { id: teamId.value }
    })
  } else {
    router.push('/projects')
  }
}

function formatMember(member) {
  return [
    member.last_name,
    member.first_name,
    member.middle_name
  ].filter(Boolean).join(' ')
}
</script>

<template>
  <div class="task-form">

    <h1>
      {{ isEdit ? 'Редактирование задачи' : 'Новая задача' }}
    </h1>

    <p v-if="loading">
      Загрузка...
    </p>

    <template v-else-if="loaded">

      <div class="epic-info">
        Большая задача:
        <strong>{{ epicName || '—' }}</strong>
      </div>

      <form novalidate @submit.prevent="save">

        <fieldset :disabled="saving">

          <label class="field">
            <span>Название *</span>
            <input
              v-model="form.name"
              type="text"
              maxlength="200"
              placeholder="Название задачи"
            />
          </label>

          <label class="field">
            <span>Описание</span>
            <textarea
              v-model="form.description"
              rows="4"
              placeholder="Опишите задачу"
            />
          </label>

          <div class="form-grid">

            <label class="field">
              <span>Дата начала</span>
              <input
                v-model="form.start_date"
                type="date"
              />
            </label>

            <label class="field">
              <span>Дедлайн</span>
              <input
                v-model="form.deadline"
                type="date"
                :min="form.start_date || undefined"
              />
            </label>

            <label class="field">
              <span>Ответственный *</span>

              <select v-model="form.assignee_id">
                <option disabled value="">
                  Выберите участника
                </option>

                <option
                  v-for="member in members"
                  :key="member.user_id"
                  :value="member.user_id"
                >
                  {{ formatMember(member) }}
                </option>
              </select>
            </label>

            <label class="field">
              <span>Приоритет</span>

              <select v-model="form.priority">
                <option value="low">Низкий</option>
                <option value="medium">Средний</option>
                <option value="high">Высокий</option>
              </select>
            </label>

          </div>

          <label class="field">
            <span>Теги</span>
            <input
              v-model="form.tags"
              type="text"
              placeholder="дизайн, разработка"
            />
          </label>

          <SubtasksEditor
            v-model="subtasks"
            :disabled="saving"
          />

        </fieldset>

        <p v-if="error" class="ui-error">
          {{ error }}
        </p>

        <div class="actions">

          <button
            type="button"
            class="ui-btn ui-btn--secondary"
            :disabled="saving"
            @click="goBack"
          >
            Отмена
          </button>

          <button
            type="submit"
            class="ui-btn"
            :disabled="saving"
          >
            {{ saving ? 'Сохранение...' : 'Сохранить' }}
          </button>

        </div>

      </form>

    </template>

    <template v-else>

      <p class="ui-error">
        {{ error }}
      </p>

      <button
        type="button"
        class="ui-btn ui-btn--secondary"
        @click="goBack"
      >
        Назад
      </button>

    </template>

  </div>
</template>

<style scoped>
.task-form {
  max-width: 900px;
  margin: 0 auto;
  padding: 25px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 8px;
}

h1 {
  margin: 0 0 20px;
  color: #536B43;
  font-size: 23px;
}

.epic-info {
  background: #e9eddf;
  color: #536B43;
  padding: 12px;
  border-radius: 5px;
  margin-bottom: 20px;
}

fieldset {
  border: none;
  margin: 0;
  padding: 0;
  min-width: 0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
  font-size: 14px;
  color: #333;
}

.field input,
.field select,
.field textarea {
  width: 100%;
  box-sizing: border-box;
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 5px;
  background: #fff;
  font: inherit;
  color: #333;
}

.field textarea {
  resize: vertical;
}

.field input:focus,
.field select:focus,
.field textarea:focus {
  outline: none;
  border-color: #6FBF3E;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0 20px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 25px;
}

.ui-error {
  margin-top: 15px;
}

@media (max-width: 600px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>