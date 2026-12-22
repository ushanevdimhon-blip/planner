<script setup>
import { reactive, ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ensureUser, roleInProject } from '@/core/roles'
import { getProject } from '@/modules/projects/api'
import TeamMembersTable from '../components/TeamMembersTable.vue'

import {
  getTeam,
  createTeam,
  updateTeam,
  addTeamMember,
  removeTeamMember,
  updateMemberRole,
  getTeamInvite,
  reissueTeamInvite
} from '../api'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => !!route.params.id)

const project = ref(null)
const teamId = ref(null)
const projectId = ref(null)
const currentRole = ref(null)

const loading = ref(true)
const busy = ref(false)
const loadError = ref('')
const error = ref('')
const message = ref('')

const savedLimit = ref(5)
const newMemberId = ref('')

const form = reactive({
  name: '',
  limit: 5,
  members: []
})

// Права доступа

const isOrganizer = computed(
  () => currentRole.value === 'organizer'
)

const canManageMembers = computed(
  () => ['organizer', 'curator'].includes(currentRole.value)
)

// Управление приглашением

const isInviteModalOpen = ref(false)
const invite = ref(null)
const inviteLoading = ref(false)
const inviteError = ref('')
const inviteMessage = ref('')

const inviteLink = computed(() => {
  if (!invite.value?.path) return ''

  return new URL(
    invite.value.path,
    window.location.origin
  ).href
})

function formatDateTime(value) {
  if (!value) return '—'

  return new Date(value).toLocaleString('ru-RU')
}

// Загрузка команды и проекта

watch(
  () => [route.params.id, route.params.projectId],
  async ([id, requestedProjectId], _, onCleanup) => {
    let active = true
    onCleanup(() => { active = false })

    loading.value = true
    loadError.value = ''
    error.value = ''
    message.value = ''
    project.value = null
    currentRole.value = null
    teamId.value = null
    form.name = ''
    form.limit = 5
    form.members = []
    savedLimit.value = 5
    isInviteModalOpen.value = false
    invite.value = null

    try {
      const user = await ensureUser()

      const team = id
        ? await getTeam(id)
        : null

      const pid = team?.project_id ?? requestedProjectId
      const p = await getProject(pid)

      if (!active) return

      project.value = p
      projectId.value = pid
      currentRole.value = roleInProject(p, user)

      const allowed = id
        ? canManageMembers.value
        : isOrganizer.value

      if (!allowed) {
        loadError.value = 'У вас нет доступа к этой странице.'
        return
      }

      if (team) {
        teamId.value = team.id
        form.name = team.name
        form.limit = team.member_limit
        savedLimit.value = team.member_limit
        form.members = team.members || []
      }

      if (
        team &&
        isOrganizer.value &&
        route.query.invite === '1'
      ) {
        await openInvite()
      }
    } catch (e) {
      if (active) {
        loadError.value = e.message || 'Ошибка загрузки команды.'
      }
    } finally {
      if (active) loading.value = false
    }
  },
  { immediate: true }
)

function goBack() {
  router.push(
    projectId.value
      ? `/projects/${projectId.value}/teams`
      : '/projects'
  )
}

// Сохранение команды

async function saveTeam() {
  error.value = ''
  message.value = ''

  if (!isOrganizer.value || busy.value) return

  const name = form.name.trim()
  const limit = Number(form.limit)

  if (!name || name.length > 100) {
    error.value = 'Введите название команды до 100 символов.'
    return
  }

  if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
    error.value = 'Лимит должен быть целым числом от 1 до 100.'
    return
  }

  if (limit < form.members.length) {
    error.value = 'Лимит не может быть меньше количества участников.'
    return
  }

  busy.value = true

  try {
    const data = {
      name,
      member_limit: limit
    }

    if (teamId.value) {
      await updateTeam(teamId.value, data)

      message.value = 'Команда успешно сохранена.'

      // Повторно получаем актуальные данные с бэкенда
      try {
        const updated = await getTeam(teamId.value)

        form.name = updated.name
        form.limit = updated.member_limit
        savedLimit.value = updated.member_limit
        form.members = updated.members || []

        // Сбрасываем ранее загруженные данные приглашения
        invite.value = null
      } catch {
        error.value =
          'Команда сохранена, но не удалось обновить данные.'
      }

    } else {
      const created = await createTeam(projectId.value, data)

      teamId.value = created.id
      savedLimit.value = created.member_limit

      await router.replace({
        path: `/teams/${created.id}/edit`,
        query: { invite: '1' }
      })
    }
  } catch (e) {
    error.value = e.message || 'Ошибка сохранения команды.'
  } finally {
    busy.value = false
  }
}

// Обновление состава команды

async function refreshMembers() {
  const data = await getTeam(teamId.value)
  form.members = data.members || []
  savedLimit.value = data.member_limit
}

async function memberAction(action, successMessage) {
  if (
    !teamId.value ||
    !canManageMembers.value ||
    busy.value
  ) return

  busy.value = true
  error.value = ''
  message.value = ''

  try {
    await action()
    message.value = successMessage

    try {
      await refreshMembers()
    } catch {
      error.value =
        'Изменение сохранено, но состав не обновился. Обновите страницу.'
    }
  } catch (e) {
    const detail = e.data?.detail

    if (
      e.status === 409 &&
      detail?.message === 'member has unfinished tasks'
    ) {
      const tasks = Array.isArray(detail.tasks)
        ? detail.tasks
        : []

      const taskList = tasks
        .map(task => `• ${task.name}`)
        .join('\n')

      error.value =
        'Нельзя удалить участника, у которого есть незавершённые задачи.\n\n' +
        (taskList ? `Список задач:\n${taskList}\n\n` : '') +
        'Сначала завершите задачи или назначьте другого исполнителя.'
    } else {
      error.value = e.message || 'Ошибка изменения состава команды.'
    }
  } finally {
    busy.value = false
  }
}
// Добавление участника

async function addParticipant() {
  error.value = ''

  const userId = Number(newMemberId.value)

  if (!Number.isSafeInteger(userId) || userId < 1) {
    error.value = 'Введите корректный ID студента.'
    return
  }

  if (form.members.length >= savedLimit.value) {
    error.value = 'Достигнут лимит участников команды.'
    return
  }

  if (form.members.some(m => m.user_id === userId)) {
    error.value = 'Этот пользователь уже состоит в команде.'
    return
  }

  await memberAction(async () => {
    await addTeamMember(teamId.value, userId)
    newMemberId.value = ''
  }, 'Участник добавлен.')
}

// Удаление участника

async function removeParticipant(userId) {
  if (!window.confirm('Удалить участника из команды?')) return

  await memberAction(
    () => removeTeamMember(teamId.value, userId),
    'Участник удалён.'
  )
}

// Изменение роли

async function changeRole(userId, role) {
  if (!['teamlead', 'student'].includes(role)) return

  await memberAction(
    () => updateMemberRole(teamId.value, userId, role),
    'Роль участника изменена.'
  )
}

// Получение реального приглашения

async function openInvite() {
  if (!isOrganizer.value || !teamId.value) return

  isInviteModalOpen.value = true
  inviteLoading.value = true
  inviteError.value = ''
  inviteMessage.value = ''
  invite.value = null

  try {
    invite.value = await getTeamInvite(teamId.value)
  } catch (e) {
    inviteError.value = e.message || 'Ошибка получения ссылки.'
  } finally {
    inviteLoading.value = false
  }
}

// Перевыпуск ссылки

async function reissueInvite() {
  if (!isOrganizer.value || inviteLoading.value) return

  const confirmed = window.confirm(
    'Перевыпустить ссылку? Старая ссылка перестанет действовать.'
  )

  if (!confirmed) return

  inviteLoading.value = true
  inviteError.value = ''
  inviteMessage.value = ''

  try {
    invite.value = await reissueTeamInvite(teamId.value)

    inviteMessage.value =
      'Новая ссылка создана. Старая ссылка больше не действует.'
  } catch (e) {
    inviteError.value = e.message || 'Ошибка перевыпуска ссылки.'
  } finally {
    inviteLoading.value = false
  }
}

async function copyLink() {
  if (!inviteLink.value) return

  try {
    await navigator.clipboard.writeText(inviteLink.value)
    inviteMessage.value = 'Ссылка скопирована.'
    inviteError.value = ''
  } catch {
    inviteError.value = 'Не удалось скопировать ссылку.'
  }
}

function closeInvite() {
  if (inviteLoading.value) return

  isInviteModalOpen.value = false

  if (route.query.invite === '1') {
    const query = { ...route.query }
    delete query.invite

    router.replace({ query })
  }
}
</script>

<template>
  <div class="form-wrapper">
    <div class="form-container">

      <h1 class="title">
        {{ isEdit ? 'Редактирование команды' : 'Создание команды' }}
      </h1>

      <p v-if="loading" class="hint">
        Загрузка...
      </p>

      <template v-else-if="loadError">
        <p class="error">{{ loadError }}</p>

        <button class="btn-secondary" @click="goBack">
          Назад
        </button>
      </template>

      <template v-else>
        <p class="project-name">
          Проект «{{ project?.name }}»
        </p>

        <div class="main-fields">
          <label class="field">
            <span>Название команды</span>

            <input
              v-model="form.name"
              type="text"
              maxlength="100"
              placeholder="Введите название"
              :disabled="!isOrganizer || busy"
            />
          </label>

          <label class="field">
            <span>Лимит участников</span>

            <input
              v-model.number="form.limit"
              type="number"
              min="1"
              max="100"
              :disabled="!isOrganizer || busy"
            />
          </label>
        </div>

        <p v-if="isOrganizer" class="hint">
          Срок действия ссылки-приглашения — 7 дней.
        </p>

        <div class="participants-section">
          <div class="section-header">
            <h2>
              Участники ({{ form.members.length }} /
              {{ teamId ? savedLimit : form.limit }})
            </h2>
          </div>

          <div
            v-if="teamId && canManageMembers"
            class="add-member-row"
          >
            <input
              v-model="newMemberId"
              type="number"
              min="1"
              placeholder="ID студента"
              :disabled="busy"
              @keydown.enter.prevent="addParticipant"
            />

            <button
              type="button"
              class="btn-add"
              :disabled="
                busy ||
                form.members.length >= savedLimit
              "
              @click="addParticipant"
            >
              + Добавить участника
            </button>
          </div>

          <TeamMembersTable
            :members="form.members"
            :can-change-role="!!teamId && canManageMembers"
            :can-remove="!!teamId && canManageMembers"
            :busy="busy"
            @remove="removeParticipant"
            @change-role="changeRole"
          />

          <p v-if="!teamId" class="hint">
            Добавление участников доступно после создания команды.
          </p>

          <p v-else-if="canManageMembers" class="hint">
            Изменения состава и ролей сохраняются сразу.
          </p>
        </div>

        <div
          v-if="teamId && isOrganizer"
          class="invite-link-section"
        >
          <button
            type="button"
            class="btn-invite"
            :disabled="busy"
            @click="openInvite"
          >
            🔗 Ссылка-приглашение
          </button>
        </div>

        <p v-if="!teamId" class="hint">
          После сохранения откроется окно со ссылкой-приглашением.
        </p>

        <p v-if="error" class="error">{{ error }}</p>
        <p v-if="message" class="success">{{ message }}</p>

        <div class="actions">
          <button
            type="button"
            class="btn-secondary"
            :disabled="busy"
            @click="goBack"
          >
            {{ isEdit ? 'К списку команд' : 'Отмена' }}
          </button>

          <button
            v-if="isOrganizer"
            type="button"
            class="btn-primary"
            :disabled="busy"
            @click="saveTeam"
          >
            {{ busy ? 'Сохранение...' : 'Сохранить команду' }}
          </button>
        </div>
      </template>
    </div>

    <Teleport to="body">
      <div
        v-if="isInviteModalOpen"
        class="modal-overlay"
        @click.self="closeInvite"
      >
        <div class="modal-content">
          <h3>Ссылка-приглашение в команду</h3>

          <p class="modal-subtitle">
            {{ form.name }} · одна ссылка на всю команду
          </p>

          <p v-if="inviteLoading" class="hint">
            Загрузка...
          </p>

          <template v-else-if="invite">
            <div class="modal-input-group">
              <input
                type="text"
                :value="inviteLink"
                readonly
              />

              <button
                class="btn-copy"
                @click="copyLink"
              >
                Скопировать
              </button>
            </div>

            <p class="hint">
              Действует до:
              {{ formatDateTime(invite.expires_at) }}
            </p>

            <p class="hint">
              Осталось мест:
              {{ invite.free_seats }} из {{ invite.member_limit }}
            </p>

            <button
              class="btn-secondary"
              @click="reissueInvite"
            >
              Перевыпустить ссылку
            </button>

            <p class="hint">
              При перевыпуске старая ссылка перестаёт работать.
            </p>
          </template>

          <button
            v-else-if="!inviteLoading"
            class="btn-secondary"
            @click="openInvite"
          >
            Повторить загрузку
          </button>

          <p v-if="inviteError" class="error">
            {{ inviteError }}
          </p>

          <p v-if="inviteMessage" class="success">
            {{ inviteMessage }}
          </p>

          <button
            class="btn-close"
            :disabled="inviteLoading"
            @click="closeInvite"
          >
            Закрыть
          </button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.form-wrapper {
  padding: 40px 20px;
  background-color: #F5EBDD;
  min-height: calc(100vh - 41px);
}

.form-container {
  max-width: 900px;
  margin: 0 auto;
  padding: 30px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 15px rgba(0,0,0,0.05);
}

.title {
  margin: 0 0 15px;
  font-size: 22px;
  color: #536B43;
  font-weight: bold;
}

.project-name {
  font-size: 14px;
  color: #777;
  margin-bottom: 20px;
}

.main-fields {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 14px;
  color: #333;
  flex: 1;
  font-weight: 500;
  min-width: 0;
}

input {
  padding: 10px;
  font-size: 14px;
  color: #333;
  background: #fff;
  border: 1px solid #ccc;
  border-radius: 4px;
  box-sizing: border-box;
}

input:focus {
  outline: none;
  border-color: #6FBF3E;
}

.participants-section {
  border: 1px solid #eee;
  padding: 20px;
  margin-bottom: 20px;
  border-radius: 6px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.section-header h2 {
  font-size: 16px;
  color: #536B43;
  margin: 0;
}

.add-member-row {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
  flex-wrap: wrap;
}

.add-member-row input {
  flex: 1;
  min-width: 120px;
}

.btn-add,
.btn-primary,
.btn-copy {
  background: #6FBF3E;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
  padding: 10px 16px;
}

.invite-link-section {
  margin-bottom: 25px;
}

.btn-invite {
  padding: 12px 20px;
  font-size: 14px;
  background: transparent;
  color: #536B43;
  border: 2px dashed #536B43;
  border-radius: 6px;
  cursor: pointer;
  width: 100%;
  font-weight: bold;
}

.btn-invite:hover {
  background: rgba(83,107,67,0.1);
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 15px;
  margin-top: 20px;
}

.btn-primary,
.btn-secondary {
  padding: 12px 24px;
  font-size: 14px;
  font-weight: bold;
  border-radius: 6px;
  cursor: pointer;
}

.btn-secondary {
  background: transparent;
  color: #666;
  border: 1px solid #ccc;
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.hint {
  font-size: 13px;
  color: #888;
  line-height: 1.5;
}

.error {
  color: #c0392b;
  font-size: 14px;
  white-space: pre-line;
  line-height: 1.5;
}
.success {
  color: #2e7d32;
  font-size: 14px;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.4);
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  z-index: 1000;
}

.modal-content {
  background: #F5EBDD;
  padding: 30px;
  border: 1px solid #536B43;
  border-radius: 8px;
  width: 100%;
  max-width: 500px;
  box-sizing: border-box;
  box-shadow: 0 10px 25px rgba(0,0,0,0.2);
}

.modal-content h3 {
  margin: 0 0 10px;
  color: #536B43;
  font-size: 20px;
}

.modal-subtitle {
  color: #555;
  font-size: 14px;
  margin-bottom: 20px;
}

.modal-input-group {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 20px;
}

.modal-input-group input {
  flex: 1;
  min-width: 0;
  border: 1px solid #536B43;
}

.btn-close {
  width: 100%;
  padding: 10px;
  margin-top: 20px;
  background: transparent;
  color: #536B43;
  border: 1px solid #536B43;
  border-radius: 4px;
  cursor: pointer;
  font-weight: bold;
}

@media (max-width: 600px) {
  .main-fields {
    flex-direction: column;
  }

  .form-container {
    padding: 20px;
  }
}
</style>