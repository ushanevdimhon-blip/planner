<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { http } from '@/core/http'
import ChangePasswordDialog from '../components/ChangePasswordDialog.vue'

const router = useRouter()
const auth = useAuthStore()

const form = reactive({
  last_name: '',
  first_name: '',
  middle_name: '',
  email: '',
  phone: '',
  organization_id: null
})

const organizations = ref([])
const currentOrganization = ref(null)

const loading = ref(true)
const loaded = ref(false)
const saving = ref(false)
const message = ref('')
const error = ref('')
const organizationError = ref('')
const isPasswordDialogOpen = ref(false)

const fullName = computed(() =>
  [form.last_name, form.first_name, form.middle_name]
    .filter(Boolean)
    .join(' ')
)

const organizationOptions = computed(() => {
  const items = [...organizations.value]

  if (
    currentOrganization.value &&
    !items.some(org => org.id === currentOrganization.value.id)
  ) {
    items.push(currentOrganization.value)
  }

  return items
})

const organizationName = computed(() =>
  organizationOptions.value.find(
    org => org.id === form.organization_id
  )?.name || 'Организация не указана'
)

function applyProfile(user) {
  form.last_name = user.last_name ?? ''
  form.first_name = user.first_name ?? ''
  form.middle_name = user.middle_name ?? ''
  form.email = user.email ?? ''
  form.phone = user.phone ?? ''
  form.organization_id = user.organization?.id ?? null

  currentOrganization.value = user.organization

  auth.setUser(user)
}

onMounted(async () => {
  try {
    const [profileResult, organizationsResult] =
      await Promise.allSettled([
        http.get('/users/me'),
        http.get('/organizations')
      ])

    if (profileResult.status === 'fulfilled') {
      applyProfile(profileResult.value)
      loaded.value = true
    } else {
      error.value = profileResult.reason?.message
        || 'Не удалось загрузить профиль'
    }

    if (organizationsResult.status === 'fulfilled') {
      organizations.value = organizationsResult.value
    } else {
      organizationError.value =
        'Не удалось загрузить список организаций'
    }
  } finally {
    loading.value = false
  }
})

async function saveProfile() {
  if (saving.value || !loaded.value) return

  error.value = ''
  message.value = ''
  saving.value = true

  try {
    const payload = {
      last_name: form.last_name.trim(),
      first_name: form.first_name.trim(),
      middle_name: form.middle_name.trim() || null,
      email: form.email.trim(),
      phone: form.phone.trim() || null
    }

    if (
      form.organization_id !== null &&
      form.organization_id !== currentOrganization.value?.id
    ) {
      payload.organization_id = form.organization_id
    }

    const updatedUser = await http.patch('/users/me', payload)

    applyProfile(updatedUser)
    message.value = 'Профиль сохранён'
  } catch (e) {
    error.value = e.message || 'Ошибка сохранения профиля'
  } finally {
    saving.value = false
  }
}

function handlePasswordChanged() {
  isPasswordDialogOpen.value = false
  error.value = ''
  message.value = 'Пароль успешно изменён'
}

function logout() {
  auth.logout()
  router.replace('/login')
}
</script>

<template>
  <div class="profile-wrapper">
    <div class="profile-container">

      <div class="top-row">
        <router-link to="/" class="back-btn">← Назад</router-link>
        <h1 class="page-title">Профиль</h1>
      </div>

      <p v-if="loading">Загрузка профиля...</p>

      <template v-else-if="loaded">

        <div class="profile-header">
          <div class="avatar">Фото</div>

          <div class="user-summary">
            <h2>{{ fullName || 'Пользователь' }}</h2>
            <p class="meta">
              {{ form.email }} · {{ organizationName }}
            </p>
          </div>
        </div>

        <form @submit.prevent="saveProfile">
          <div class="form-grid">

            <label class="field">
              <span>Фамилия</span>
              <input
                v-model="form.last_name"
                type="text"
                maxlength="50"
                required
              />
            </label>

            <label class="field">
              <span>Имя</span>
              <input
                v-model="form.first_name"
                type="text"
                maxlength="50"
                required
              />
            </label>

            <label class="field">
              <span>Отчество</span>
              <input
                v-model="form.middle_name"
                type="text"
                maxlength="50"
              />
            </label>

            <label class="field">
              <span>Почта</span>
              <input
                v-model="form.email"
                type="email"
                maxlength="100"
                required
              />
            </label>

            <label class="field">
              <span>Телефон</span>
              <input
                v-model="form.phone"
                type="tel"
                maxlength="20"
              />
            </label>

            <label class="field">
              <span>Организация</span>

              <select
                v-model="form.organization_id"
                :disabled="!!organizationError"
              >
                <option :value="null" disabled>
                  Выберите организацию
                </option>

                <option
                  v-for="org in organizationOptions"
                  :key="org.id"
                  :value="org.id"
                >
                  {{ org.name }}
                </option>
              </select>

              <small v-if="organizationError" class="error">
                {{ organizationError }}
              </small>
            </label>

          </div>

          <p v-if="error" class="error">{{ error }}</p>
          <p v-if="message" class="ok">{{ message }}</p>

          <div class="actions-row">

            <button
              type="submit"
              class="btn-primary"
              :disabled="saving"
            >
              {{ saving ? 'Сохраняем...' : 'Сохранить' }}
            </button>

            <div class="right-actions">
              <button
                type="button"
                class="btn-secondary"
                @click="isPasswordDialogOpen = true"
              >
                Сменить пароль
              </button>

              <button
                type="button"
                class="btn-logout"
                @click="logout"
              >
                Выйти
              </button>
            </div>

          </div>
        </form>

      </template>

      <template v-else>
        <p class="error">{{ error }}</p>
        <button class="btn-logout" @click="logout">
          Выйти
        </button>
      </template>

    </div>

    <ChangePasswordDialog
      v-if="isPasswordDialogOpen"
      @close="isPasswordDialogOpen = false"
      @success="handlePasswordChanged"
    />
  </div>
</template>

<style scoped>
.profile-wrapper {
  padding: 40px 20px;
  background-color: #F5EBDD;
  min-height: calc(100vh - 50px);
}

.profile-container {
  max-width: 900px;
  margin: 0 auto;
  padding: 30px;
  background: #fff;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.top-row {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 25px;
}

.back-btn {
  padding: 8px 16px;
  border: 1px solid #ccc;
  color: #555;
  text-decoration: none;
  border-radius: 4px;
  font-size: 14px;
}

.page-title {
  margin: 0;
  color: #333;
  font-size: 22px;
}

.profile-header {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 30px;
}

.avatar {
  width: 110px;
  height: 110px;
  border-radius: 50%;
  border: 2px solid #ccc;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #888;
  background: #fafafa;
}

.user-summary h2 {
  margin: 0 0 6px 0;
  color: #333;
}

.meta {
  margin: 0;
  color: #777;
  font-size: 14px;
}

.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 14px;
  color: #333;
  font-weight: 500;
}

input,
select {
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: #fff;
}

.actions-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 20px;
  gap: 12px;
}

.right-actions {
  display: flex;
  gap: 12px;
}

.btn-primary {
  padding: 12px 24px;
  background: #6FBF3E;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-secondary {
  padding: 12px 20px;
  background: transparent;
  color: #536B43;
  border: 2px solid #536B43;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
}

.btn-logout {
  padding: 12px 20px;
  background: transparent;
  color: #c0392b;
  border: 1px solid #c0392b;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
}

.error {
  color: #e74c3c;
}

.ok {
  color: #2e7d32;
}
</style>