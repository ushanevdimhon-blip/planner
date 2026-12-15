<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getProject, getProjectTeams } from '@/modules/projects/api'
import { ensureUser, roleInProject } from '@/core/roles'

const route = useRoute()
const id = route.params.id
const project = ref(null)
const teams = ref([])
const loading = ref(true)
const error = ref('')
const denied = ref(false)

onMounted(async () => {
  try {
    const [p, user] = await Promise.all([getProject(id), ensureUser()])
    project.value = p
    // Страница только для Организатора и Куратора
    if (!['organizer', 'curator'].includes(roleInProject(p, user))) {
      denied.value = true
      return
    }
    teams.value = await getProjectTeams(id)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <p v-if="loading" class="ui-muted">Загрузка...</p>

  <template v-else-if="denied || error">
    <p class="ui-error">{{ denied ? 'Страница доступна только Организатору и Куратору проекта.' : error }}</p>
    <RouterLink to="/projects" class="ui-btn ui-btn--secondary">К списку проектов</RouterLink>
  </template>

  <template v-else>
    <div class="page-head">
      <h1>Команды проекта «{{ project.name }}»</h1>
      <!-- TODO: форма создания команды — отдельная задача -->
      <button type="button" class="ui-btn" disabled title="Форма создания команды — следующая задача">
        Создать команду
      </button>
    </div>

    <table v-if="teams.length" class="ui-table">
      <thead>
        <tr>
          <th>Название</th>
          <th>Участники</th>
          <th></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in teams" :key="t.id">
          <td>{{ t.name }}</td>
          <td>{{ t.member_count }} из {{ t.member_limit }}</td>
          <td class="ui-cell-actions">
            <RouterLink :to="`/teams/${t.id}`" class="ui-btn">Перейти</RouterLink>
            <!-- TODO: редактирование команды — отдельная задача -->
            <button type="button" class="ui-btn ui-btn--secondary" disabled title="Редактирование команды — следующая задача">
              Изменить
            </button>
          </td>
        </tr>
      </tbody>
    </table>
    <div v-else class="ui-empty">В этом проекте пока нет команд.</div>

    <div class="ui-actions">
      <RouterLink :to="`/projects/${id}`" class="ui-btn ui-btn--secondary">К проекту</RouterLink>
    </div>
  </template>
</template>
