<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getInvite,
  acceptInvite,
  inviteStateMessage,
  inviteErrorMessage
} from '@/modules/invitations/api'

import { useAuthStore } from '@/modules/auth/stores/auth.store'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const token = computed(() => route.params.token)

const invite = ref(null)
const loading = ref(true)
const sending = ref(false)
const error = ref('')
const accepted = ref(false)

const registerTo = computed(
  () => `/invite/${token.value}/register`
)

const loginTo = computed(() => ({
  path: '/login',
  query: {
    redirect: `/invite/${token.value}`
  }
}))

const isActive = computed(
  () => invite.value?.state === 'active'
)

const membersText = computed(() => {
  if (!invite.value) return ''

  return `${invite.value.members_count} из ${invite.value.member_limit}`
})

watch(
  token,
  async (value, _, onCleanup) => {
    let active = true
    onCleanup(() => { active = false })

    loading.value = true
    error.value = ''
    invite.value = null
    accepted.value = false

    try {
      const data = await getInvite(value)

      if (active) {
        invite.value = data
      }
    } catch (e) {
      if (active) {
        error.value = inviteErrorMessage(e)
      }
    } finally {
      if (active) {
        loading.value = false
      }
    }
  },
  { immediate: true }
)

async function onAccept() {
  if (!isActive.value || sending.value) return

  error.value = ''
  sending.value = true

  try {
    const result = await acceptInvite(token.value)

    accepted.value = true

    // Запоминаем команду: страница проекта потом найдёт её без перебора
    if (result?.team_id && result?.project_id && auth.user?.id) {
      try {
        localStorage.setItem(`planner:my-team:${auth.user.id}:${result.project_id}`, String(result.team_id))
      } catch {
        // Без localStorage просто не запоминаем
      }
    }

    // Сразу открываем рабочую область команды
    if (result?.team_id) {
      await router.push(`/teams/${result.team_id}/overview`)
    } else {
      await router.push('/projects')
    }
  } catch (e) {
    error.value = inviteErrorMessage(e)
  } finally {
    sending.value = false
  }
}

// Отклонение не требует запроса к API
function onDecline() {
  router.push('/projects')
}
</script>

<template>
  <header class="card-header">
    Планировщик ПП
  </header>

  <div class="page-wrapper">
    <div class="card">
      <h1>Вас пригласили в команду</h1>

      <p v-if="loading" class="muted">
        Загрузка...
      </p>

      <template v-else>
        <template v-if="invite">
          <div class="info">
            <p>
              <span class="label">Проект:</span>
              {{ invite.project_name }}
            </p>

            <p>
              <span class="label">Команда:</span>
              {{ invite.team_name }}
            </p>

            <p>
              <span class="label">Куратор проекта:</span>
              {{ invite.curator_name || 'Не назначен' }}
            </p>

            <p>
              <span class="label">Участники:</span>
              {{ membersText }}
            </p>
          </div>

          <p v-if="!isActive" class="error-box">
            {{ inviteStateMessage(invite.state) }}
          </p>
        </template>

        <p v-if="error" class="error-box">
          {{ error }}
        </p>

        <p v-if="accepted" class="success">
          Вы приняли приглашение!
        </p>

        <!-- Пользователь авторизован -->
        <div
          v-if="isActive && !accepted && auth.isLoggedIn"
          class="actions"
        >
          <button
            class="btn primary"
            :disabled="sending"
            @click="onAccept"
          >
            {{ sending ? 'Подождите...' : 'Принять приглашение' }}
          </button>

          <button
            class="btn secondary"
            :disabled="sending"
            @click="onDecline"
          >
            Отклонить
          </button>
        </div>

        <!-- Пользователь не авторизован -->
        <template v-if="isActive && !auth.isLoggedIn">
          <div class="actions">
            <RouterLink
              :to="registerTo"
              class="btn primary"
            >
              Зарегистрироваться
            </RouterLink>
          </div>

          <p class="switch">
            Уже есть аккаунт?

            <RouterLink :to="loginTo">
              Войти
            </RouterLink>
          </p>
        </template>

        <!-- Недействительное приглашение -->
        <div v-if="!isActive" class="actions">
          <RouterLink
            :to="auth.isLoggedIn ? '/projects' : '/login'"
            class="btn secondary"
          >
            {{ auth.isLoggedIn ? 'К проектам' : 'К странице входа' }}
          </RouterLink>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
.card-header {
  padding: 14px 24px;
  background: #536B43;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
}

.page-wrapper {
  background: #F5EBDD;
  min-height: calc(100vh - 50px);
  padding: 50px 20px;
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 560px;
  margin: 0 auto;
  padding: 30px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: #fff;
  color: #333;
  box-sizing: border-box;
}

h1 {
  margin: 0 0 24px;
  font-size: 22px;
  color: #536B43;
}

p {
  margin: 0 0 12px;
  font-size: 14px;
}

.info {
  padding: 20px;
  background: #faf8f3;
  border: 1px solid #e1dbcf;
  border-radius: 6px;
  margin-bottom: 20px;
}

.info p:last-child {
  margin-bottom: 0;
}

.label {
  color: #777;
}

.muted {
  color: #888;
}

.error-box {
  padding: 12px;
  color: #c0392b;
  background: #fff3f1;
  border: 1px solid #e2b3ad;
  border-radius: 6px;
  white-space: pre-line;
}

.success {
  color: #2e7d32;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 20px;
}

.btn {
  flex: 1;
  padding: 12px 16px;
  font-size: 14px;
  font-weight: bold;
  text-align: center;
  text-decoration: none;
  border-radius: 6px;
  cursor: pointer;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.primary {
  color: #fff;
  background: #6FBF3E;
  border: 1px solid #6FBF3E;
}

.secondary {
  color: #536B43;
  background: transparent;
  border: 1px solid #536B43;
}

.switch {
  margin: 18px 0 0;
  text-align: center;
  font-size: 13px;
  color: #777;
}

.switch a {
  color: #536B43;
  font-weight: bold;
  text-decoration: none;
}
</style>