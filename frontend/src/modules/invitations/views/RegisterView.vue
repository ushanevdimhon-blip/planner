<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getOrganizations } from '@/modules/organizations/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

import {
  getInvite,
  registerByInvite,
  inviteStateMessage,
  inviteErrorMessage
} from '@/modules/invitations/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const token = route.params.token

const form = reactive({
  last_name: '',
  first_name: '',
  middle_name: '',
  phone: '',
  email: '',
  organization_id: null,
  login: '',
  password: ''
})

const organizations = ref([])
const invite = ref(null)
const loading = ref(true)
const sending = ref(false)
const error = ref('')

const isActive = computed(
  () => invite.value?.state === 'active'
)

const loginTo = {
  path: '/login',
  query: {
    redirect: `/invite/${token}`
  }
}

onMounted(async () => {
  try {
    invite.value = await getInvite(token)

    if (!isActive.value) {
      error.value = inviteStateMessage(invite.value.state)
      return
    }

    if (!auth.isLoggedIn) {
      organizations.value = await getOrganizations()
    }
  } catch (e) {
    error.value = inviteErrorMessage(e)
  } finally {
    loading.value = false
  }
})

async function submit() {
  if (
    !isActive.value ||
    sending.value ||
    auth.isLoggedIn
  ) return

  error.value = ''

  if (
    !form.last_name.trim() ||
    !form.first_name.trim() ||
    !form.email.trim() ||
    !form.organization_id ||
    form.login.trim().length < 3
  ) {
    error.value = 'Заполните все обязательные поля.'
    return
  }

  if (form.password.length < 8) {
    error.value = 'Пароль должен содержать не менее 8 символов.'
    return
  }

  sending.value = true

  try {
    const payload = {
      last_name: form.last_name.trim(),
      first_name: form.first_name.trim(),
      middle_name: form.middle_name.trim() || null,
      phone: form.phone.trim() || null,
      email: form.email.trim(),
      organization_id: Number(form.organization_id),
      login: form.login.trim(),
      password: form.password
    }

    const result = await registerByInvite(token, payload)

    if (!result?.access_token) {
      throw new Error('Сервер не вернул токен авторизации.')
    }

    auth.setUser(null)
    auth.setToken(result.access_token)

    // После регистрации нужно отдельно принять приглашение
    await router.replace(`/invite/${token}`)
  } catch (e) {
    error.value = inviteErrorMessage(e)
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <header class="card-header">
    Планировщик ПП
  </header>

  <div class="page-wrapper">
    <div class="card">
      <h1>Регистрация по приглашению</h1>

      <p v-if="loading" class="muted">
        Загрузка...
      </p>

      <template v-else>
        <p v-if="invite" class="subtitle">
          {{ invite.project_name }} · {{ invite.team_name }}
        </p>

        <template v-if="auth.isLoggedIn && isActive">
          <p>Вы уже вошли в систему.</p>

          <RouterLink
            :to="`/invite/${token}`"
            class="back-link"
          >
            Вернуться к приглашению
          </RouterLink>
        </template>

        <form
          v-else-if="isActive && organizations.length"
          class="card-body"
          @submit.prevent="submit"
        >
          <div class="row">
            <label class="field">
              <span>Фамилия *</span>

              <input
                v-model="form.last_name"
                type="text"
                maxlength="50"
                required
                autocomplete="family-name"
              />
            </label>

            <label class="field">
              <span>Имя *</span>

              <input
                v-model="form.first_name"
                type="text"
                maxlength="50"
                required
                autocomplete="given-name"
              />
            </label>
          </div>

          <label class="field">
            <span>Отчество</span>

            <input
              v-model="form.middle_name"
              type="text"
              maxlength="50"
            />
          </label>

          <div class="row">
            <label class="field">
              <span>Телефон</span>

              <input
                v-model="form.phone"
                type="tel"
                maxlength="20"
                placeholder="+7 900 000-00-00"
                autocomplete="tel"
              />
            </label>

            <label class="field">
              <span>Почта *</span>

              <input
                v-model="form.email"
                type="email"
                maxlength="100"
                required
                placeholder="name@example.com"
                autocomplete="email"
              />
            </label>
          </div>

          <label class="field">
            <span>Организация *</span>

            <select
              v-model="form.organization_id"
              required
            >
              <option :value="null" disabled>
                Выберите организацию
              </option>

              <option
                v-for="o in organizations"
                :key="o.id"
                :value="o.id"
              >
                {{ o.name }}
              </option>
            </select>
          </label>

          <div class="row">
            <label class="field">
              <span>Логин *</span>

              <input
                v-model="form.login"
                type="text"
                minlength="3"
                maxlength="50"
                autocomplete="username"
                required
              />
            </label>

            <label class="field">
              <span>Пароль *</span>

              <input
                v-model="form.password"
                type="password"
                minlength="8"
                maxlength="128"
                autocomplete="new-password"
                required
              />
            </label>
          </div>

          <p class="hint">
            Пароль должен содержать не менее 8 символов.
          </p>

          <button
            type="submit"
            :disabled="sending"
          >
            {{ sending ? 'Регистрация...' : 'Зарегистрироваться' }}
          </button>

          <p class="switch">
            Уже есть аккаунт?
            <RouterLink :to="loginTo">
              Войти
            </RouterLink>
          </p>
        </form>

        <p
          v-else-if="isActive && !organizations.length && !error"
          class="error"
        >
          Нет доступных организаций для регистрации.
        </p>

        <p v-if="error" class="error">
          {{ error }}
        </p>

        <RouterLink
          v-if="!isActive"
          :to="`/invite/${token}`"
          class="back-link"
        >
          К приглашению
        </RouterLink>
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
  min-height: calc(100vh - 50px);
  padding: 40px 20px;
  background: #F5EBDD;
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 760px;
  margin: 0 auto;
  padding: 30px;
  border: 1px solid #ddd;
  border-radius: 8px;
  background: #fff;
  color: #333;
  box-sizing: border-box;
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

h1 {
  margin: 0 0 15px;
  font-size: 22px;
  color: #536B43;
}

.subtitle {
  margin-bottom: 24px;
  color: #777;
  font-size: 14px;
}

.row {
  display: flex;
  gap: 16px;
}

.row .field {
  flex: 1;
  min-width: 0;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

input,
select {
  width: 100%;
  padding: 10px;
  font-size: 14px;
  color: #333;
  background: #fff;
  border: 1px solid #ccc;
  border-radius: 4px;
  box-sizing: border-box;
}

input:focus,
select:focus {
  outline: none;
  border-color: #6FBF3E;
}

button {
  padding: 12px;
  font-size: 14px;
  font-weight: bold;
  color: #fff;
  background: #6FBF3E;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.error {
  margin-top: 16px;
  padding: 12px;
  color: #c0392b;
  background: #fff3f1;
  border: 1px solid #e2b3ad;
  border-radius: 4px;
  white-space: pre-line;
}

.hint,
.muted {
  margin: 0;
  color: #888;
  font-size: 13px;
}

.switch {
  margin: 0;
  text-align: center;
  font-size: 13px;
  color: #888;
}

.switch a,
.back-link {
  color: #536B43;
  font-weight: bold;
  text-decoration: none;
}

@media (max-width: 600px) {
  .row {
    flex-direction: column;
  }

  .card {
    padding: 20px;
  }
}
</style>