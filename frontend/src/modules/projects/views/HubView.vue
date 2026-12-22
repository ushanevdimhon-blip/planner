<script setup>
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getProjects } from '@/modules/projects/api'
import { loadCurators, curatorOf } from '@/core/curator'
import { formatDate } from '@/core/format'

const auth = useAuthStore()
const projects = ref([])
const curators = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    projects.value = await getProjects()
    // Если бэкенд прислал только номер куратора, подставляем имя из списка кураторов
    if (projects.value.some((p) => !p.curator && p.curator_id)) curators.value = await loadCurators()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page-head">
    <h1>Проекты</h1>
    <!-- Только Организатору -->
    <RouterLink v-if="auth.isOrganizer" to="/projects/new" class="ui-btn">Создать проект</RouterLink>
  </div>

  <p v-if="loading" class="ui-muted">Загрузка...</p>
  <p v-else-if="error" class="ui-error">{{ error }}</p>

  <table v-else-if="projects.length" class="ui-table">
    <thead>
      <tr>
        <th>Название</th>
        <th>Даты</th>
        <th>Куратор</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="p in projects" :key="p.id">
        <td><RouterLink :to="`/projects/${p.id}`">{{ p.name }}</RouterLink></td>
        <td>{{ formatDate(p.start_date) }} — {{ formatDate(p.end_date) }}</td>
        <td>{{ curatorOf(p, curators) ?? 'Не назначен' }}</td>
      </tr>
    </tbody>
  </table>

  <!-- Пустой список с пояснением -->
  <div v-else class="ui-empty">
    <template v-if="auth.isOrganizer">
      Проектов пока нет. Нажмите «Создать проект», чтобы добавить первый.
    </template>
    <template v-else>
      У вас пока нет проектов: вы не состоите ни в одной команде. Если вас пригласили,
      откройте ссылку-приглашение и примите его — после этого проект появится здесь.
    </template>
  </div>
</template>
