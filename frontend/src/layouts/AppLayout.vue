<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getMe } from '@/modules/users/api'
import { USE_MOCK } from '@/core/config'
import { MOCK_ROLES, getMockUser, setMockRole } from '@/core/mockRole'
import NotificationBell from '@/modules/notifications/components/NotificationBell.vue'
import '@/assets/ui.css'

const auth = useAuthStore()
const mockRole = ref(getMockUser())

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
  <div class="app-shell">
    <header class="app-header">
      <span class="brand">Планировщик ПП</span>
      <nav>
        <RouterLink to="/projects">Главная</RouterLink>
        <RouterLink to="/schedule">Расписание</RouterLink>
        <RouterLink to="/profile">Профиль</RouterLink>
      </nav>

      <NotificationBell class="bell" />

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
  </div>
</template>

<style scoped>
.app-shell {
  flex: 1;
  background: var(--c-page);
  color: var(--c-text);
}

.app-header {
  display: flex;
  align-items: center;
  gap: 32px;
  padding: 12px 24px;
  background: var(--c-header);
  color: var(--c-page);
}
.brand {
  font-size: 17px;
  font-weight: bold;
}
nav {
  display: flex;
  gap: 22px;
  font-size: 14px;
}
nav a {
  padding: 4px 0;
  color: var(--c-page);
  text-decoration: none;
  opacity: 0.8;
  border-bottom: 2px solid transparent;
}
nav a:hover {
  opacity: 1;
}
nav a.router-link-active {
  opacity: 1;
  border-bottom-color: var(--c-accent);
}


.bell {
  margin-left: auto;
}
.role-switch {
  margin-left: 8px;
  font-size: 12px;
}
.role-switch select {
  margin-left: 6px;
  padding: 3px 6px;
  color: var(--c-page);
  background: rgba(0, 0, 0, 0.18);
  border: 1px solid rgba(245, 235, 221, 0.5);
  border-radius: 6px;
}
.role-switch option {
  color: #2e3a26;
  background: #fff;
}
</style>