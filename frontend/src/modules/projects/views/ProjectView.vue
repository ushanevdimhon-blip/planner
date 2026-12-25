<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getProject, deleteProject } from '@/modules/projects/api'
import DeleteWithConfirm from '@/components/DeleteWithConfirm.vue'
import { getTeam } from '@/modules/teams/api'
import { formatDate } from '@/core/format'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { ensureUser, roleInProject } from '@/core/roles'
import { loadCurators, curatorOf } from '@/core/curator'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const project = ref(null)
const curators = ref([])
const myTeamId = ref(null)
const verifiedTeamRole = ref(null)
const loading = ref(true)
const error = ref('')

// Права текущего пользователя
const myRole = computed(
  () => roleInProject(project.value, auth.user)
    || verifiedTeamRole.value
)

const canManage = computed(
  () => ['organizer', 'curator'].includes(myRole.value)
)

const canEdit = computed(
  () => myRole.value === 'organizer'
)

const canEnterTeam = computed(
  () => !!myTeamId.value
    && ['teamlead', 'student'].includes(verifiedTeamRole.value)
)

// Бэкенд пока не присылает my_team_id и не отдаёт студенту список его команд.
// Временно ищем свою команду перебором номеров: чужие команды отвечают 404, находится только своя.
// Когда бэкенд начнёт отдавать my_team_id в проекте, этот поиск не понадобится.
async function scanForTeam(p, user, key) {
  const BATCH = 10
  const MAX = 200

  for (let from = 1; from <= MAX; from += BATCH) {
    const ids = Array.from({ length: BATCH }, (_, i) => from + i)
    const teams = await Promise.all(ids.map((id) => getTeam(id).catch(() => null)))

    for (const team of teams) {
      if (!team || Number(team.project_id) !== Number(p.id)) continue

      const member = team.members?.find((m) => Number(m.user_id) === Number(user.id))
      if (!member || !['teamlead', 'student'].includes(member.role)) continue

      try {
        localStorage.setItem(key, String(team.id))
      } catch {
        // Без localStorage просто не запоминаем
      }
      return { id: team.id, role: member.role }
    }
  }

  return null
}

// Определение команды текущего пользователя
async function resolveTeam(p, user, queryTeamId) {
  if (!user?.id) return null

  const role = roleInProject(p, user)

  if (['organizer', 'curator'].includes(role)) {
    return null
  }

  const key = `planner:my-team:${user.id}:${p.id}`

  let cachedId = null

  try {
    cachedId = localStorage.getItem(key)
  } catch {
    // Продолжаем работу, даже если localStorage недоступен
  }

  // Проверяем ID из API, URL и сохранённых данных
  const candidates = [
    p.my_team_id,
    queryTeamId,
    cachedId
  ]
    .map(Number)
    .filter(id => Number.isSafeInteger(id) && id > 0)

  for (const teamId of new Set(candidates)) {
    try {
      const team = await getTeam(teamId)

      // Проверяем, относится ли команда к текущему проекту
      if (Number(team.project_id) !== Number(p.id)) {
        continue
      }

      // Проверяем принадлежность пользователя к команде
      const member = team.members?.find(
        item => Number(item.user_id) === Number(user.id)
      )

      if (!member) continue

      if (!['teamlead', 'student'].includes(member.role)) {
        continue
      }

      // Запоминаем только проверенную команду
      try {
        localStorage.setItem(key, String(team.id))
      } catch {
        // Отсутствие localStorage не блокирует переход
      }

      return {
        id: team.id,
        role: member.role
      }

    } catch (e) {
      if (
        [403, 404].includes(e.status) &&
        Number(cachedId) === teamId
      ) {
        try {
          localStorage.removeItem(key)
        } catch {
          // Игнорируем ошибку хранилища
        }
      }
    }
  }

  // Нигде не нашли: ищем среди команд
  return scanForTeam(p, user, key)
}

// Загрузка страницы проекта
watch(
  () => [route.params.id, route.query.teamId],
  async ([id, queryTeamId], _, onCleanup) => {
    if (!id) return

    let active = true
    onCleanup(() => { active = false })

    loading.value = true
    error.value = ''
    project.value = null
    myTeamId.value = null
    verifiedTeamRole.value = null
    curators.value = []

    try {
      const [p, user] = await Promise.all([
        getProject(id),
        ensureUser()
      ])

      if (!active) return

      project.value = p

      const team = await resolveTeam(p, user, queryTeamId)

      if (!active) return

      myTeamId.value = team?.id ?? null
      verifiedTeamRole.value = team?.role ?? null

      // Загрузка информации о кураторе
      if (!p.curator && p.curator_id) {
        try {
          const data = await loadCurators()

          if (active) {
            curators.value = data
          }
        } catch {
          // Ошибка загрузки кураторов не блокирует страницу
        }
      }

    } catch (e) {
      if (active) {
        error.value = e.message || 'Ошибка загрузки проекта.'
      }
    } finally {
      if (active) {
        loading.value = false
      }
    }
  },
  { immediate: true }
)
</script>

<template>
  <p v-if="loading" class="ui-muted">
    Загрузка...
  </p>

  <template v-else-if="error">
    <p class="ui-error">{{ error }}</p>

    <RouterLink
      to="/projects"
      class="ui-btn ui-btn--secondary"
    >
      К списку проектов
    </RouterLink>
  </template>

  <template v-else-if="project">
    <div class="page-head">
      <h1>{{ project.name }}</h1>
    </div>

    <div class="ui-card info">
      <p>
        <span class="label">Цель:</span>
        {{ project.goal || '—' }}
      </p>

      <p>
        <span class="label">Описание:</span>
        {{ project.description || '—' }}
      </p>

      <p>
        <span class="label">Даты:</span>
        {{ formatDate(project.start_date) }} —
        {{ formatDate(project.end_date) }}
      </p>

      <p>
        <span class="label">Куратор:</span>
        {{ curatorOf(project, curators) ?? 'Не назначен' }}
      </p>

      <div class="ui-actions">

        <!-- Организатор и куратор -->
        <RouterLink
          v-if="canManage"
          :to="`/projects/${project.id}/teams`"
          class="ui-btn"
        >
          Команды
        </RouterLink>

        <!-- Только организатор -->
        <RouterLink
          v-if="canEdit"
          :to="`/projects/${project.id}/edit`"
          class="ui-btn ui-btn--secondary"
        >
          Редактировать
        </RouterLink>

        <!-- Только организатор: удаление проекта -->
        <DeleteWithConfirm
          v-if="canEdit"
          label="Удалить проект"
          title="Удалить проект?"
          :message="`Проект «${project.name}» будет удалён вместе со всеми его командами, задачами, спринтами и протоколами.`"
          :action="() => deleteProject(project.id)"
          @deleted="router.push('/projects')"
        />

        <!-- Студент и тимлид -->
        <RouterLink
          v-if="canEnterTeam"
          :to="`/teams/${myTeamId}/overview`"
          class="ui-btn"
        >
          Перейти в рабочую область
        </RouterLink>

        <RouterLink
          to="/projects"
          class="ui-btn ui-btn--secondary"
        >
          К списку проектов
        </RouterLink>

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