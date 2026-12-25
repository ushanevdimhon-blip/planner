<script setup>
import { onMounted, onBeforeUnmount } from 'vue'
import { ref, computed, watch, provide, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { http } from '@/core/http'
import { ensureUser } from '@/core/roles'

const route = useRoute()
const teamId = route.params.id

// Общая обёртка .page ограничивает ширину: на время работы в команде снимаем ограничение
onMounted(() => document.querySelector('main.page')?.classList.add('page--wide'))
onBeforeUnmount(() => document.querySelector('main.page')?.classList.remove('page--wide'))
const teamId = computed(() => route.params.id)

const team = ref(null)
const loading = ref(true)
const error = ref('')

provide('currentTeam', team)

watch(teamId, async (id, _, onCleanup) => {
  let active = true
  onCleanup(() => { active = false })

  team.value = null
  loading.value = true
  error.value = ''

  try {
    const data = await http.get(`/teams/${id}`)
    if (active) team.value = data
  } catch (e) {
    if (active) {
      error.value = [403, 404].includes(e.status)
        ? 'Команда не найдена или у вас нет доступа.'
        : e.message
    }
  } finally {
    if (active) loading.value = false
  }
}, { immediate: true })

// Расширение рабочей области команды
onMounted(() => {
  document.querySelector('main.page')?.classList.add('page--wide')
})

onBeforeUnmount(() => {
  document.querySelector('main.page')?.classList.remove('page--wide')
})

// Запоминаем команду текущего участника проекта
watch(team, async (value) => {
  if (!value) return

  try {
    const user = await ensureUser()

    const member = value.members?.find(
      m => m.user_id === user?.id
    )

    if (!member) return

    if (!['teamlead', 'student'].includes(member.role)) return

    localStorage.setItem(
      `planner:my-team:${user.id}:${value.project_id}`,
      String(value.id)
    )
  } catch {
    // Ошибка сохранения не должна мешать работе команды
  }
}, { immediate: true })
</script>

<template>
  <div class="workspace-wrapper">
    <div class="workspace-container">

      <router-link
        :to="team
          ? {
              path: `/projects/${team.project_id}`,
              query: { teamId: team.id }
            }
          : '/projects'"
        class="back-btn"
      >
        ← К странице проекта
      </router-link>

      <p v-if="loading">Загрузка...</p>
      <p v-else-if="error" class="ui-error">{{ error }}</p>

      <template v-else-if="team">

        <h1 class="page-title">
          Рабочая область: {{ team.name }}
        </h1>

        <nav class="tabs-nav">
          <router-link
            :to="`/teams/${teamId}/overview`"
            class="tab-link"
            active-class="active"
          >Обзор</router-link>

          <router-link
            :to="`/teams/${teamId}/backlog`"
            class="tab-link"
            active-class="active"
          >Бэклог</router-link>

          <router-link
            :to="`/teams/${teamId}/kanban`"
            class="tab-link"
            active-class="active"
          >Канбан</router-link>

          <router-link
            :to="`/teams/${teamId}/protocols`"
            class="tab-link"
            active-class="active"
          >Протоколы</router-link>
        </nav>

        <div class="tab-content">
          <router-view />
        </div>

      </template>
    </div>
  </div>
</template>

<style scoped>
.workspace-wrapper { padding: 20px 24px; background-color: #F5EBDD; min-height: calc(100vh - 50px); }
.workspace-container { width: 100%; padding: 24px 30px; box-sizing: border-box; background-color: #fff; border: 1px solid #ddd; border-radius: 8px; }
.back-btn { display: inline-block; padding: 8px 16px; border: 1px solid #ccc; color: #555; text-decoration: none; font-size: 14px; border-radius: 4px; margin-bottom: 20px; }
.page-title { color: #333; font-size: 20px; margin: 0 0 20px 0; font-weight: bold; }
.tabs-nav { display: flex; margin-bottom: 25px; }
.tab-link { padding: 10px 25px; background-color: #fff; color: #666; text-decoration: none; font-size: 14px; border: 1px solid #ccc; border-right: none; }
.tab-link:first-child { border-top-left-radius: 4px; border-bottom-left-radius: 4px; }
.tab-link:last-child { border-right: 1px solid #ccc; border-top-right-radius: 4px; border-bottom-right-radius: 4px; }
.tab-link.active { background-color: #536B43; color: #fff; border-color: #536B43; }
.tab-content { color: #333; padding-top: 10px; }
</style>

<!-- Не scoped: стили для общей обёртки .page из AppLayout -->
<style>
.page.page--wide { max-width: none; margin: 0; padding: 0; }
</style>
.workspace-wrapper {
  padding: 20px 24px;
  background-color: #F5EBDD;
  min-height: calc(100vh - 50px);
}

.workspace-container {
  width: 100%;
  padding: 24px 30px;
  box-sizing: border-box;
  background-color: #fff;
  border: 1px solid #ddd;
  border-radius: 8px;
}

.back-btn {
  display: inline-block;
  padding: 8px 16px;
  border: 1px solid #ccc;
  color: #555;
  text-decoration: none;
  font-size: 14px;
  border-radius: 4px;
  margin-bottom: 20px;
}

.page-title {
  color: #333;
  font-size: 20px;
  margin: 0 0 20px 0;
  font-weight: bold;
}

.tabs-nav {
  display: flex;
  margin-bottom: 25px;
}

.tab-link {
  padding: 10px 25px;
  background-color: #fff;
  color: #666;
  text-decoration: none;
  font-size: 14px;
  border: 1px solid #ccc;
  border-right: none;
}

.tab-link:first-child {
  border-top-left-radius: 4px;
  border-bottom-left-radius: 4px;
}

.tab-link:last-child {
  border-right: 1px solid #ccc;
  border-top-right-radius: 4px;
  border-bottom-right-radius: 4px;
}

.tab-link.active {
  background-color: #536B43;
  color: #fff;
  border-color: #536B43;
}

.tab-content {
  color: #333;
  padding-top: 10px;
}
</style>

<!-- Стили общей обёртки из AppLayout -->
<style>
.page.page--wide {
  max-width: none;
  margin: 0;
  padding: 0;
}
</style>
