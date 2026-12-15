<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getMockUser } from '@/core/mockRole'
import { USE_MOCK } from '@/core/config'
import { getProtocols } from '../api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const teamId = route.params.id

const protocols = ref([])
const loading = ref(true)
const error = ref('')

const isTeamlead = computed(() => {
  if (USE_MOCK) return getMockUser() === 'teamlead'
  return ['teamlead', 'Тимлид', 'team_lead'].includes(auth.user?.role)
})

onMounted(async () => {
  try {
    protocols.value = await getProtocols(teamId)
  } catch (e) {
    error.value = e.message || 'Не удалось загрузить протоколы'
  } finally {
    loading.value = false
  }
})

const openProtocol = (id) => {
  router.push(`/teams/${teamId}/protocols/${id}`)
}
</script>

<template>
  <div class="protocols-page">
    <div class="page-head">
      <div class="head-left">
        <router-link :to="`/teams/${teamId}/overview`" class="ui-btn ui-btn--secondary">
          ← Назад
        </router-link>
        <h2>Протоколы</h2>
      </div>

      <router-link
        v-if="isTeamlead"
        :to="`/teams/${teamId}/protocols/new`"
        class="ui-btn"
      >
        Создать протокол
      </router-link>
    </div>

    <p v-if="loading" class="ui-muted">Загрузка...</p>
    <p v-else-if="error" class="ui-error">{{ error }}</p>

    <template v-else>
      <table v-if="protocols.length" class="ui-table protocols-table">
        <thead>
          <tr>
            <th>Дата собрания</th>
            <th>Тема</th>
            <th>Задач создано</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="p in protocols"
            :key="p.id"
            class="clickable-row"
            @click="openProtocol(p.id)"
          >
            <td>{{ p.date }}</td>
            <td>{{ p.topic }}</td>
            <td>{{ p.tasks_count }}</td>
          </tr>
        </tbody>
      </table>

      <div v-else class="ui-empty">
        <h3>Протоколов пока нет</h3>
        <p>
          {{ isTeamlead
            ? 'Нажмите «Создать протокол», чтобы зафиксировать итоги первой встречи.'
            : 'Протоколы появятся здесь после того, как Тимлид создаст первый протокол собрания.' }}
        </p>
      </div>

      <p v-if="protocols.length" class="hint">
        Нажмите на протокол, чтобы открыть его
      </p>
    </template>
  </div>
</template>

<style scoped>
.protocols-page {
  padding: 10px 0;
}

.page-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  gap: 16px;
}

.head-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.head-left h2 {
  margin: 0;
  font-size: 18px;
  color: #536B43;
}

.protocols-table {
  width: 100%;
  border-collapse: collapse;
}

.clickable-row {
  cursor: pointer;
  transition: background 0.15s;
}

.clickable-row:hover {
  background: #f7f4ee;
}

.hint {
  margin-top: 10px;
  font-size: 13px;
  color: #888;
}

.ui-empty {
  padding: 30px;
  text-align: center;
  border: 1px dashed #ccc;
  border-radius: 6px;
  color: #666;
}

.ui-empty h3 {
  margin: 0 0 8px;
  color: #536B43;
}
</style>