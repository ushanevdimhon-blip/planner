<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { USE_MOCK } from '@/core/config'
import { getMockRole, getMockUser } from '@/core/mockRole'
import { api } from '../api'
import { mockOptions } from '../api/mock'
import { useKanbanSocket } from '../composables/useKanbanSocket'
import KanbanColumn from '../components/KanbanColumn.vue'
import KanbanCard from '../components/KanbanCard.vue'
import SprintHeader from '../components/SprintHeader.vue'
import CloseSprintDialog from '../components/CloseSprintDialog.vue'
import BoardSettingsDialog from '../components/BoardSettingsDialog.vue'
import TaskCreateDialog from '../components/TaskCreateDialog.vue'

const COLUMNS = [
  { status: 'planned', title: 'Запланировано', color: '#d4d4cf' },
  { status: 'in_progress', title: 'В работе', color: '#f6b873' },
  { status: 'in_review', title: 'На проверке', color: '#f4e06d' },
  { status: 'done', title: 'Готово', color: '#9fd67f' },
]

const teamId = useRoute().params.id
const auth = useAuthStore()
const { sprint, tasks, fields, members, loading, error, online, pending, move, run } = useKanbanSocket(teamId)

// Организатор и куратор — роли учётной записи, тимлид и студент — роли в команде
const role = computed(() => {
  if (USE_MOCK) return getMockRole()
  if (['organizer', 'curator'].includes(auth.user?.role)) return auth.user.role
  return members.value.find((m) => m.user_id === auth.user?.id)?.role
})
// Права из docs/permissions.md
const MOCK_IDS = { teamlead: 1, student: 2, student2: 3 }
const userId = computed(() => (USE_MOCK ? MOCK_IDS[getMockUser()] ?? null : auth.user?.id ?? null))
// Двигает Тимлид любую карточку, Студент только свою; Куратор и Организатор доску только смотрят
const canMoveAny = computed(() => ['teamlead', 'student'].includes(role.value))
const canMoveCard = (t) => role.value === 'teamlead' || (role.value === 'student' && t.assignee_id === userId.value)
const canRemove = computed(() => ['organizer', 'curator', 'teamlead'].includes(role.value))
const canCreateSprint = computed(() => ['teamlead', 'curator', 'organizer'].includes(role.value))
// task:write — только Тимлид
const canCreate = computed(() => role.value === 'teamlead')
const canManage = computed(() => ['curator', 'teamlead'].includes(role.value))

const byStatus = (status) => tasks.value.filter((t) => t.status === status).sort((a, b) => a.id - b.id)
const openTasks = computed(() => tasks.value.filter((t) => t.status !== 'done'))

function assignee(task) {
  const m = task.assignee ?? members.value.find((x) => x.user_id === task.assignee_id)
  return m ? `${m.last_name} ${m.first_name[0]}.` : ''
}

const dialog = ref('') // '', 'close', 'settings' или 'task'

async function closeSprint(data) {
  await run(() => api.closeSprint(teamId, sprint.value.id, data))
  dialog.value = ''
}
async function createTask(data) {
  await run(() => api.createTask(teamId, { ...data, sprint_id: sprint.value.id, status: 'planned' }))
  dialog.value = ''
}
async function saveSettings(next) {
  if (await run(() => api.saveSettings(teamId, next))) fields.value = next
  dialog.value = ''
}
</script>

<template>
  <p v-if="loading" class="ui-muted">Загружаю доску…</p>
  <div v-else class="board-page">
    <SprintHeader
      :sprint="sprint"
      :can-manage="canManage"
      :can-create="canCreateSprint"
      @create="(data) => run(() => api.createSprint(teamId, data))"
      @close="dialog = 'close'"
    />

    <div class="toolbar">
      <div class="buttons">
        <button v-if="canCreate && sprint && USE_MOCK" class="ui-btn" @click="dialog = 'task'">Создать задачу</button>
        <button v-if="canManage" class="ui-btn ui-btn--secondary" @click="dialog = 'settings'">Настроить теги и поля</button>
      </div>
      <label v-if="USE_MOCK" class="ui-muted">
        <input v-model="mockOptions.failNext" type="checkbox" />
        Тест: следующий запрос вернёт ошибку
      </label>
    </div>

    <p v-if="error" class="ui-error" role="alert">{{ error }}</p>

    <div v-if="sprint" class="board">
      <KanbanColumn
        v-for="(col, i) in COLUMNS"
        :key="col.status"
        :status="col.status"
        :title="col.title"
        :color="col.color"
        :count="byStatus(col.status).length"
        :disabled="!canMoveAny"
        @drop="move"
      >
        <KanbanCard
          v-for="t in byStatus(col.status)"
          :key="t.id"
          :task="t"
          :assignee="assignee(t)"
          :fields="fields"
          :first="i === 0"
          :last="i === COLUMNS.length - 1"
          :busy="pending.has(t.id)"
          :can-move="canMoveCard(t)"
          :can-remove="canRemove"
          @shift="(step) => move(t.id, COLUMNS[i + step].status)"
          @remove="run(() => api.removeFromSprint(teamId, sprint.id, t.id))"
        />
      </KanbanColumn>
    </div>
    <p v-else class="ui-empty">Задачи появятся на доске после создания спринта.</p>

    <CloseSprintDialog
      v-if="dialog === 'close' && sprint"
      :sprint="sprint"
      :open-tasks="openTasks"
      @confirm="closeSprint"
      @close="dialog = ''"
    />
    <TaskCreateDialog
      v-if="dialog === 'task'"
      :members="members"
      @create="createTask"
      @close="dialog = ''"
    />
    <BoardSettingsDialog
      v-if="dialog === 'settings'"
      :fields="fields"
      @save="saveSettings"
      @close="dialog = ''"
    />
  </div>
</template>

<style scoped>
.board-page { display: flex; flex-direction: column; gap: 14px; }
.toolbar { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 13px; }
.buttons { display: flex; gap: 8px; flex-wrap: wrap; }
.board { display: grid; grid-template-columns: repeat(4, minmax(190px, 1fr)); gap: 10px; overflow-x: auto; }
.ui-error, p { margin: 0; }
</style>
