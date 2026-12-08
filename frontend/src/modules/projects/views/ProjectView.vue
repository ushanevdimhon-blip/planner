<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getProject } from '@/modules/projects/api'
import { formatDate } from '@/core/format'

const route = useRoute()
const project = ref(null)
const loading = ref(true)
const error = ref('')

// Кнопки зависят от роли пользователя в этом проекте
const canManage = computed(() => ['organizer', 'curator'].includes(project.value?.my_role))
const canEdit = computed(() => project.value?.my_role === 'organizer')
const canEnterTeam = computed(
  () => ['teamlead', 'student'].includes(project.value?.my_role) && project.value?.my_team_id,
)

watch(
  () => route.params.id,
  async (id) => {
    loading.value = true
    error.value = ''
    try {
      project.value = await getProject(id)
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  },
  { immediate: true },
)
</script>

<template>
  <p v-if="loading" class="ui-muted">Загрузка...</p>

  <template v-else-if="error">
    <p class="ui-error">{{ error }}</p>
    <RouterLink to="/projects" class="ui-btn ui-btn--secondary">К списку проектов</RouterLink>
  </template>

  <template v-else-if="project">
    <div class="page-head">
      <h1>{{ project.name }}</h1>
    </div>

    <div class="ui-card info">
      <p><span class="label">Цель:</span> {{ project.goal }}</p>
      <p><span class="label">Описание:</span> {{ project.description || '—' }}</p>
      <p>
        <span class="label">Даты:</span>
        {{ formatDate(project.start_date) }} — {{ formatDate(project.end_date) }}
      </p>
      <p>
        <span class="label">Куратор:</span>
        {{ project.curator ? project.curator.full_name : 'Не назначен' }}
      </p>

      <div class="ui-actions">
        <RouterLink v-if="canManage" :to="`/projects/${project.id}/teams`" class="ui-btn">Команды</RouterLink>
        <RouterLink v-if="canEdit" :to="`/projects/${project.id}/edit`" class="ui-btn ui-btn--secondary">
          Редактировать
        </RouterLink>
        <RouterLink v-if="canEnterTeam" :to="`/teams/${project.my_team_id}`" class="ui-btn">
          Перейти в рабочую область
        </RouterLink>
        <RouterLink to="/projects" class="ui-btn ui-btn--secondary">К списку проектов</RouterLink>
      </div>
    </div>
  </template>
</template>

<style scoped>
.info p {
  margin: 0 0 10px;
  font-size: 14px;
}
.label {
  color: var(--c-muted);
}
</style>
