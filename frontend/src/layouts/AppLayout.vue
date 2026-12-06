<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getMe } from '@/modules/users/api'
import { USE_MOCK } from '@/core/config'
import { MOCK_ROLES, getMockRole, setMockRole } from '@/core/mockRole'
import '@/assets/ui.css'

const auth = useAuthStore()
const mockRole = ref(getMockRole())

onMounted(async () => {
  try {
    auth.setUser(await getMe())
  } catch {
    auth.setUser(null)
  }
})

function onRoleChange() {
  setMockRole(mockRole.value)
  location.reload()
}
</script>

<template>
  <header class="app-header">
    <span class="brand">Планировщик ПП</span>
    <nav>
      <RouterLink to="/projects">Главная</RouterLink>
      <span class="off" title="Скоро">Расписание</span>
      <span class="off" title="Скоро">Уведомления</span>
      <span class="off" title="Скоро">Профиль</span>
    </nav>

    <!-- Только на заглушках: переключатель роли для проверки страниц -->
    <label v-if="USE_MOCK" class="role-switch">
      Роль (тест):
      <select v-model="mockRole" @change="onRoleChange">
        <option v-for="r in MOCK_ROLES" :key="r.value" :value="r.value">{{ r.label }}</option>
      </select>
    </label>
  </header>

  <main class="page">
    <RouterView />
  </main>
</template>

<style scoped>
.app-header {
  display: flex;
  align-items: center;
  gap: 32px;
  padding: 10px 20px;
  background-color: #5b7fbf;
  color: #000;
  font-weight: bold;
}
.brand { font-size: 16px; }
nav { display: flex; gap: 20px; font-size: 14px; }
nav a { color: #000; text-decoration: none; opacity: 0.75; }
nav a.router-link-active { opacity: 1; text-decoration: underline; }
nav .off { opacity: 0.4; cursor: default; }
.role-switch { margin-left: auto; font-size: 12px; font-weight: normal; }
.role-switch select { margin-left: 6px; padding: 2px 4px; }
</style>
