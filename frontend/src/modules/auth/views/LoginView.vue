<script setup>
import { ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { http } from '@/core/http'
import { loginUser } from '@/modules/auth/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const form = reactive({ login: '', password: '' })
const errors = reactive({ login: false, password: false })
const error = ref('')
const sending = ref(false)

// После входа возвращаем туда, откуда пришли (например, на страницу приглашения).
// Принимаем только путь внутри приложения: «//evil.com» и полные URL отбрасываем.
function safeRedirect(target) {
  return typeof target === 'string' && target.startsWith('/') && !target.startsWith('//')
    ? target
    : '/'
}

const submit = async () => {
  error.value = ''
  errors.login = !form.login
  errors.password = !form.password
  if (form.password && form.password.length < 8) {
    errors.password = true
    error.value = 'Пароль должен содержать минимум 8 символов'
  }
  if (errors.login || errors.password) return

  sending.value = true
  try {
    const data = await loginUser({ login: form.login, password: form.password })
    auth.setToken(data.access_token)

    // Профиль нужен для ролей на экранах (бэкенд отдаёт last_name, first_name, role)
    const me = await http.get('/users/me')
    auth.setUser({
      id: me.id,
      full_name: [me.last_name, me.first_name, me.middle_name].filter(Boolean).join(' '),
      system_role: me.role, // admin | organizer | curator | customer | student
    })

    router.replace(safeRedirect(route.query.redirect))
  } catch (err) {
    auth.logout() // если токен уже сохранён, а профиль не загрузился
    if (err.status === 401) error.value = 'Неверный логин или пароль'
    else if (err.status) error.value = err.message
    else error.value = 'Ошибка подключения к серверу'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <header class="card-header">Планировщик ПП</header>
  <div class="card">

    <form class="card-body" @submit.prevent="submit">
      <h1>Вход в систему</h1>

      <!-- Поле Логин -->
      <label class="field">
        <span>Логин</span>
        <input v-model="form.login" type="text" placeholder="Введите логин"
          :class="{ invalid: errors.login }"
          @input="errors.login = false" />
      </label>

      <!-- Поле Пароль -->
      <label class="field">
        <span>Пароль</span>
        <input v-model="form.password" type="password" placeholder="••••••••"
          :class="{ invalid: errors.password }"
          @input="errors.password = false" />
      </label>

      <!-- Вывод ошибок -->
      <p v-if="error" class="error">{{ error }}</p>

      <!-- Кнопка Войти -->
      <button type="submit" :disabled="sending">
        {{ sending ? 'Входим...' : 'Войти' }}
      </button>

      <!-- Регистрация только по ссылке-приглашению (№20) -->
      <p class="register-hint">Доступ к регистрации предоставляется по приглашению организатора</p>

    </form>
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
  box-sizing: border-box;
}

.card {
  width: 50%;
  max-width: 1000px;
  height: 470px; 
  margin: 50px auto;
  display: flex;
  border: 1px solid #888;
  background: #121212;
}

.card-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
  padding: 20px 40px 24px;
}

h1 {
  margin: 0 0 2px;
  font-size: 20px;
  color: #ffffff;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
}

input {
  width: 100%;
  padding: 8px 10px;
  font-size: 14px;
  color: #eee;
  background: #121212;
  border: 1px solid #888;
  box-sizing: border-box;
}

input::placeholder {
  color: #666;
}

button {
  margin-top: 4px;
  padding: 10px;
  font-size: 15px;
  font-weight: bold;
  color: #ccc;
  background: #1f2937;
  border: 1px solid #5b7fbf;
  border-radius: 8px;
  cursor: pointer;
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}

.error {
  margin: 0;
  color: #e74c3c;
  font-size: 13px;
}

input.invalid {
  border-color: #e74c3c;
}

.register-hint {
  margin: 10px 0 0;
  text-align: center;
  font-size: 13px;
  color: #888;
}
</style>