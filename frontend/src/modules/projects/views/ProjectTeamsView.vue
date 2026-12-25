<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getProject, getProjectTeams } from '@/modules/projects/api'
import { ensureUser, roleInProject } from '@/core/roles'

const route = useRoute()
const id = route.params.id

const project = ref(null)
const teams = ref([])
const currentRole = ref(null)
const loading = ref(true)
const error = ref('')
const denied = ref(false)

const isOrganizer = computed(
  () => currentRole.value === 'organizer'
)

onMounted(async () => {
  try {
    const [p, user] = await Promise.all([getProject(id), ensureUser()])
    project.value = p
    // Страница только для Организатора и Куратора
    if (!['organizer', 'curator'].includes(roleInProject(p, user))) {
    const [p, user] = await Promise.all([
      getProject(id),
      ensureUser()
    ])

    project.value = p
    currentRole.value = roleInProject(p, user)

    if (!['organizer', 'curator'].includes(currentRole.value)) {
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
  <p v-if="loading" class="ui-muted">
    Загрузка...
  </p>

  <template v-else-if="denied || error">
    <p class="ui-error">
      {{
        denied
          ? 'Страница доступна только Организатору и Куратору проекта.'
          : error
      }}
    </p>

    <RouterLink
      to="/projects"
      class="ui-btn ui-btn--secondary"
    >
      К списку проектов
    </RouterLink>
  </template>

  <template v-else>
    <div class="page-head">
      <h1>Команды проекта «{{ project.name }}»</h1>
      
      <!-- ЗАМЕНИЛИ КНОПКУ НА ССЫЛКУ -->
      <RouterLink :to="`/projects/${id}/teams/new`" class="ui-btn">

      <RouterLink
        v-if="isOrganizer"
        :to="`/projects/${id}/teams/new`"
        class="ui-btn"
      >
        Создать команду
      </RouterLink>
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
          <td>{{ t.members_count }} из {{ t.member_limit }}</td>

          <td class="ui-cell-actions">
            <RouterLink :to="`/teams/${t.id}`" class="ui-btn">Перейти</RouterLink>
            
            <!-- ЗАМЕНИЛИ КНОПКУ НА ССЫЛКУ -->
            <RouterLink :to="`/teams/${t.id}/edit`" class="ui-btn ui-btn--secondary">
              Изменить
            <RouterLink
              :to="`/teams/${t.id}`"
              class="ui-btn"
            >
              Перейти
            </RouterLink>

            <RouterLink
              :to="`/teams/${t.id}/edit`"
              class="ui-btn ui-btn--secondary"
            >
              {{ isOrganizer ? 'Изменить' : 'Изменить состав' }}
            </RouterLink>
          </td>
        </tr>
      </tbody>
    </table>
    
    <div v-else class="ui-empty">В этом проекте пока нет команд.</div>

    <div v-else class="ui-empty">
      В этом проекте пока нет команд.
    </div>

    <div class="ui-actions">
      <RouterLink
        :to="`/projects/${id}`"
        class="ui-btn ui-btn--secondary"
      >
        К проекту
      </RouterLink>
    </div>
  </template>
</template>