<script setup>
import { reactive, ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import ChangePasswordDialog from '../components/ChangePasswordDialog.vue'

const router = useRouter()
const auth = useAuthStore()

const form = reactive({
  full_name: 'Иванов Алексей',
  email: 'ivanov@mail.ru',
  phone: '+7 900 000-00-00',
  organization: 'НИУ ВШЭ'
})

const isPasswordDialogOpen = ref(false)
const saving = ref(false)
const message = ref('')
const error = ref('')

onMounted(() => {
  // Если в auth.store уже есть пользователь — подставим его данные
  const u = auth.user
  if (u) {
    form.full_name = [u.last_name, u.first_name].filter(Boolean).join(' ') || form.full_name
    form.email = u.email || form.email
    form.phone = u.phone || form.phone
    form.organization = u.organization || form.organization
  }
})

const saveProfile = async () => {
  error.value = ''
  message.value = ''
  saving.value = true
  try {
    // Заглушка сохранения (потом заменишь на API PATCH /users/me)
    await new Promise((r) => setTimeout(r, 400))
    message.value = 'Профиль сохранён'
  } catch (e) {
    error.value = 'Ошибка сохранения профиля'
  } finally {
    saving.value = false
  }
}

const handleChangePassword = async (payload) => {
  // Заглушка смены пароля (потом заменишь на POST /api/v1/auth/change-password)
  await new Promise((r) => setTimeout(r, 500))

  if (payload.current_password !== 'password123') {
    throw new Error('Неверный текущий пароль')
  }
  isPasswordDialogOpen.value = false
  message.value = 'Пароль успешно изменён'
}

const logout = () => {
  localStorage.removeItem('token')
  if (auth.setUser) auth.setUser(null)
  router.push('/login')
}
</script>

<template>
  <div class="profile-wrapper">
    <div class="profile-container">
      <div class="top-row">
        <router-link to="/" class="back-btn">← Назад</router-link>
        <h1 class="page-title">Профиль</h1>
      </div>

      <div class="profile-header">
        <div class="avatar">Фото</div>
        <div class="user-summary">
          <h2>{{ form.full_name || 'Пользователь' }}</h2>
          <p class="meta">{{ form.email }} · {{ form.organization }}</p>
        </div>
      </div>

      <div class="form-grid">
        <label class="field">
          <span>ФИО</span>
          <input v-model="form.full_name" type="text" />
        </label>

        <label class="field">
          <span>Почта</span>
          <input v-model="form.email" type="email" />
        </label>

        <label class="field">
          <span>Телефон</span>
          <input v-model="form.phone" type="tel" />
        </label>

        <label class="field">
          <span>Организация</span>
          <input v-model="form.organization" type="text" />
        </label>
      </div>

      <p v-if="error" class="error">{{ error }}</p>
      <p v-if="message" class="ok">{{ message }}</p>

      <div class="actions-row">
        <button class="btn-primary" :disabled="saving" @click="saveProfile">
          {{ saving ? 'Сохраняем...' : 'Сохранить' }}
        </button>

        <div class="right-actions">
          <button class="btn-secondary" @click="isPasswordDialogOpen = true">
            Сменить пароль
          </button>
          <button class="btn-logout" @click="logout">
            Выйти
          </button>
        </div>
      </div>
    </div>

    <ChangePasswordDialog
      v-if="isPasswordDialogOpen"
      @close="isPasswordDialogOpen = false"
      @submit="handleChangePassword"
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

input {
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

.error { color: #e74c3c; }
.ok { color: #2e7d32; }
</style>