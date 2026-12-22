<script setup>
import { ref, computed, inject, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { ensureUser } from '@/core/roles'
import { getProtocols } from '../api'

const route = useRoute()
const auth = useAuthStore()

const teamId = computed(() => route.params.id)
const team = inject('currentTeam', ref(null))

const protocols = ref([])
const loading = ref(true)
const error = ref('')

const isTeamlead = computed(() =>
  team.value?.members?.some(
    member =>
      Number(member.user_id) === Number(auth.user?.id) &&
      member.role === 'teamlead'
  ) ?? false
)

onMounted(async () => {
  try {
    await ensureUser()
  } catch (e) {
    error.value = e.message
  }
})

watch(teamId, async (id, _, onCleanup) => {
  let active = true
  onCleanup(() => { active = false })

  loading.value = true
  error.value = ''
  protocols.value = []

  try {
    const data = await getProtocols(id)
    if (active) protocols.value = data
  } catch (e) {
    if (active) {
      error.value = e.message || 'Не удалось загрузить протоколы'
    }
  } finally {
    if (active) loading.value = false
  }
}, { immediate: true })

const formatMeetingDate = (value) => {
  if (!value) return '—'

  const date = new Date(value)

  if (Number.isNaN(date.getTime())) return value

  return date.toLocaleDateString('ru-RU')
}
</script>

<template>
  <div class="protocols-page">
    <div class="page-head">
      <div class="head-left">
        <RouterLink
          :to="`/teams/${teamId}/overview`"
          class="ui-btn ui-btn--secondary"
        >
          ← Назад
        </RouterLink>

        <h2>Протоколы</h2>
      </div>

      <RouterLink
        v-if="isTeamlead"
        :to="`/teams/${teamId}/protocols/new`"
        class="ui-btn"
      >
        Создать протокол
      </RouterLink>
    </div>

    <p v-if="loading" class="ui-muted">
      Загрузка...
    </p>

    <p v-else-if="error" class="ui-error">
      {{ error }}
    </p>

    <template v-else>
      <table v-if="protocols.length" class="ui-table">
        <thead>
          <tr>
            <th>Дата собрания</th>
            <th>Тема</th>
            <th>Задач создано</th>
          </tr>
        </thead>

        <tbody>
          <tr v-for="protocol in protocols" :key="protocol.id">
            <td>
              {{ formatMeetingDate(protocol.meeting_date) }}
            </td>

            <td>
              <RouterLink
                :to="`/teams/${teamId}/protocols/${protocol.id}`"
              >
                {{ protocol.topic }}
              </RouterLink>
            </td>

            <td>{{ protocol.tasks_count }}</td>
          </tr>
        </tbody>
      </table>

      <div v-else class="ui-empty">
        <h3>Протоколов пока нет</h3>

        <p v-if="isTeamlead">
          Нажмите «Создать протокол», чтобы добавить
          протокол первого собрания.
        </p>

        <p v-else>
          Протоколы появятся после создания тимлидом.
        </p>
      </div>

      <p v-if="protocols.length" class="hint">
        Нажмите на тему протокола, чтобы открыть его.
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
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 20px;
}

.head-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.head-left h2 {
  margin: 0;
  color: #536B43;
  font-size: 20px;
}

.hint {
  color: #888;
  font-size: 13px;
  margin-top: 15px;
}
</style>