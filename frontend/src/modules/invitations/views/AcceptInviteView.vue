<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getInvite, acceptInvite, declineInvite } from '@/modules/invitations/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

// Токен приглашения берём из ссылки: /invite/:token
const route = useRoute()
const router = useRouter()
const token = route.params.token
const auth = useAuthStore()

// Куда вести невошедшего человека: после регистрации/входа он вернётся на эту страницу
const registerTo = `/invite/${token}/register`
const loginTo = { path: '/login', query: { redirect: `/invite/${token}` } }

const invite = ref(null)
const loading = ref(true)
const sending = ref(false)
const error = ref('')
const result = ref('') // '' | 'accepted' | 'declined'

onMounted(async () => {
  try {
    invite.value = await getInvite(token)
  } catch (e) {
    // Срок истёк, мест нет, уже в команде и т.п. — текст приходит с бэкенда
    error.value = e.message
  } finally {
    loading.value = false
  }
})

const membersText = computed(() => {
  if (!invite.value) return ''
  const { members, member_limit } = invite.value
  const names = members.length ? members.join(', ') : 'пока никого'
  return `${names} (${members.length} из ${member_limit})`
})

let redirectTimer = null
onBeforeUnmount(() => clearTimeout(redirectTimer))

async function answer(action, status) {
  error.value = ''
  sending.value = true
  try {
    await action(token)
    result.value = status
    if (status === 'accepted') {
      redirectTimer = setTimeout(() => router.push('/projects'), 1000)
    }
  } catch (e) {
    // Например, место заняли, пока человек думал
    error.value = e.message
  } finally {
    sending.value = false
  }
}

const onAccept = () => answer(acceptInvite, 'accepted')
const onDecline = () => answer(declineInvite, 'declined')
</script>

<template>
  <header class="card-header">Планировщик ПП</header>
  <div class="card">
    <h1>Вас пригласили в команду</h1>

    <p v-if="loading" class="muted">Загрузка...</p>

    <template v-if="invite">
      <p><span class="label">Проект:</span> {{ invite.project }} · {{ invite.team }}</p>
      <p><span class="label">Куратор проекта:</span> {{ invite.curator }}</p>
      <p class="members"><span class="label">Состав:</span> {{ membersText }}</p>
    </template>

    <p v-if="error" class="error-box">{{ error }}</p>
    <p v-if="result === 'accepted'" class="ok">Вы приняли приглашение!</p>
    <p v-if="result === 'declined'" class="muted">Вы отклонили приглашение.</p>

    <!-- Вошёл в систему: можно принять или отклонить -->
    <div v-if="invite && !result && auth.isLoggedIn" class="actions">
      <button class="btn primary" :disabled="sending" @click="onAccept">
        {{ sending ? 'Подождите...' : 'Принять приглашение' }}
      </button>
      <button class="btn secondary" :disabled="sending" @click="onDecline">Отклонить</button>
    </div>

    <!-- Не вошёл: принять нельзя (нужна авторизация), предлагаем регистрацию или вход -->
    <template v-if="invite && !result && !auth.isLoggedIn">
      <div class="actions">
        <RouterLink :to="registerTo" class="btn primary">Зарегистрироваться</RouterLink>
      </div>
      <p class="switch">
        Уже есть аккаунт? <RouterLink :to="loginTo">Войти</RouterLink>
      </p>
    </template>
  </div>
</template>

<style scoped>
.card-header {
  width: 100%;
  padding: 10px 20px;
  background-color: #5b7fbf;
  color: #000;
  font-size: 16px;
  font-weight: bold;
}

.card {
  width: 90%;
  max-width: 560px;
  margin: 50px auto;
  padding: 24px 32px 28px;
  border: 1px solid #888;
  background: #121212;
}

h1 {
  margin: 0 0 16px;
  font-size: 20px;
  color: #ffffff;
}

p {
  margin: 0 0 10px;
  font-size: 14px;
}

.label {
  color: #aaa;
}

.members {
  margin-bottom: 18px;
}

.muted {
  color: #aaa;
}

.error-box {
  padding: 10px 12px;
  color: #f5b7b1;
  background: rgba(231, 76, 60, 0.15);
  border: 1px solid #e74c3c;
}

.ok {
  color: #2ecc71;
}

.actions {
  display: flex;
  gap: 12px;
  margin-top: 8px;
}

.btn {
  flex: 1;
  padding: 10px;
  font-size: 15px;
  font-weight: bold;
  text-align: center;
  text-decoration: none;
  border-radius: 8px;
  cursor: pointer;
}
.btn:disabled {
  opacity: 0.6;
  cursor: default;
}

.primary {
  color: #ccc;
  background: #1f2937;
  border: 1px solid #5b7fbf;
}

.secondary {
  color: #ccc;
  background: transparent;
  border: 1px solid #888;
}
.switch {
  margin: 14px 0 0;
  text-align: center;
  font-size: 13px;
  color: #888;
}
.switch a {
  color: #5b7fbf;
  font-weight: bold;
  text-decoration: none;
}
</style>
