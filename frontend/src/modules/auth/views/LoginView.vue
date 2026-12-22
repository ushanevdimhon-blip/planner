<script setup>
import { ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { http } from '@/core/http'
import { loginUser } from '@/modules/auth/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const form = reactive({
  login: '',
  password: ''
})

const errors = reactive({
  login: false,
  password: false
})

const error = ref('')
const sending = ref(false)

function safeRedirect(target) {
  return typeof target === 'string'
    && target.startsWith('/')
    && !target.startsWith('//')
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
    const data = await loginUser({
      login: form.login,
      password: form.password
    })

    auth.setToken(data.access_token)

    const me = await http.get('/users/me')

    auth.setUser({
      id: me.id,
      full_name: [
        me.last_name,
        me.first_name,
        me.middle_name
      ].filter(Boolean).join(' '),
      system_role: me.role
    })

    router.replace(safeRedirect(route.query.redirect))

  } catch (err) {
    auth.logout()

    if (err.status === 401) {
      error.value = 'Неверный логин или пароль'
    } else if (err.status) {
      error.value = err.message
    } else {
      error.value = 'Ошибка подключения к серверу'
    }

  } finally {
    sending.value = false
  }
}
</script>

<template>
  <header class="card-header">
    Планировщик ПП
  </header>

  <main class="page-wrapper">
    <div class="card">

      <form class="card-body" @submit.prevent="submit">
        <h1>Вход в систему</h1>

        <label class="field">
          <span>Логин</span>

          <input
            v-model="form.login"
            type="text"
            placeholder="Введите логин"
            autocomplete="username"
            :disabled="sending"
            :class="{ invalid: errors.login }"
            @input="errors.login = false"
          />
        </label>

        <label class="field">
          <span>Пароль</span>

          <input
            v-model="form.password"
            type="password"
            placeholder="••••••••"
            autocomplete="current-password"
            :disabled="sending"
            :class="{ invalid: errors.password }"
            @input="errors.password = false"
          />
        </label>

        <p v-if="error" class="error" role="alert">
          {{ error }}
        </p>

        <button type="submit" :disabled="sending">
          {{ sending ? 'Входим...' : 'Войти' }}
        </button>

        <p class="register-hint">
          Доступ к регистрации предоставляется
          по приглашению организатора.
        </p>

      </form>
    </div>
  </main>
</template>

<style scoped>
.card-header {
  width: 100%;
  padding: 14px 24px;
  background: #536B43;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  box-sizing: border-box;
}

.page-wrapper {
  min-height: calc(100vh - 48px);
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding: 80px 20px;
  background: #F5EBDD;
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 440px;
  background: #fff;
  border: 1px solid #ddd6c9;
  border-radius: 12px;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.05);
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 36px;
}

h1 {
  margin: 0 0 8px;
  font-size: 24px;
  font-weight: bold;
  color: #536B43;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 7px;
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

input {
  width: 100%;
  padding: 12px 14px;
  font-size: 14px;
  color: #333;
  background: #fff;
  border: 1px solid #ccc;
  border-radius: 6px;
  box-sizing: border-box;
  transition: border-color 0.2s, box-shadow 0.2s;
}

input::placeholder {
  color: #999;
}

input:focus {
  outline: none;
  border-color: #6FBF3E;
  box-shadow: 0 0 0 3px rgba(111, 191, 62, 0.12);
}

input.invalid {
  border-color: #c0392b;
}

input:disabled {
  background: #f5f5f5;
}

button {
  width: 100%;
  padding: 13px;
  margin-top: 4px;
  font-size: 15px;
  font-weight: bold;
  color: #fff;
  background: #6FBF3E;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}

button:hover:not(:disabled) {
  background: #5da82f;
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error {
  margin: 0;
  padding: 12px;
  color: #c0392b;
  background: #fff3f1;
  border: 1px solid #e2b3ad;
  border-radius: 6px;
  font-size: 13px;
}

.register-hint {
  margin: 0;
  padding-top: 18px;
  border-top: 1px solid #eee8dd;
  text-align: center;
  font-size: 13px;
  line-height: 1.6;
  color: #888;
}

@media (max-width: 600px) {
  .page-wrapper {
    padding: 40px 16px;
  }

  .card-body {
    padding: 26px 22px;
  }

  h1 {
    font-size: 22px;
  }
}
</style>