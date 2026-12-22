<script setup>
import {
  ref,
  computed,
  watch,
  inject,
  provide
} from 'vue'

import { useRoute } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getBacklog } from '../api'

import EpicRow from '../components/EpicRow.vue'
import EpicCreateForm from '../components/EpicCreateForm.vue'
import MoveToSprint from '../components/MoveToSprint.vue'

import {
  useSprintTransferPermission
} from '../sprintPermissions'

const route = useRoute()
const auth = useAuthStore()

const teamId = computed(() => route.params.id)
const currentTeam = inject('currentTeam', ref(null))
const currentUser = computed(() => auth.user)

// Создание и редактирование — только тимлид
const canWrite = computed(() =>
  currentTeam.value?.members?.some(member =>
    member.user_id === auth.user?.id &&
    member.role === 'teamlead'
  ) || false
)

// Перенос — организатор, куратор или тимлид
const canMove = useSprintTransferPermission(
  currentTeam,
  currentUser
)

provide('canMoveTasks', canMove)

const epics = ref([])
const expandedIds = ref([])
const selectedIds = ref([])
const loading = ref(true)
const error = ref('')
const message = ref('')

let requestId = 0

async function loadBacklog(openEpicId = null) {
  const request = ++requestId

  loading.value = true
  error.value = ''

  try {
    const data = await getBacklog(teamId.value)

    if (request !== requestId) return

    if (!Array.isArray(data)) {
      throw new Error('Неожиданный формат ответа бэклога')
    }

    epics.value = data

    const availableIds = new Set(
      data.flatMap(epic =>
        epic.tasks.map(task => task.id)
      )
    )

    selectedIds.value = selectedIds.value.filter(
      id => availableIds.has(id)
    )

    if (openEpicId != null) {
      expandedIds.value = [
        ...new Set([...expandedIds.value, openEpicId])
      ]
    }

  } catch (e) {
    if (request === requestId) {
      error.value = e.message
    }
  } finally {
    if (request === requestId) {
      loading.value = false
    }
  }
}

function toggleEpic(id) {
  if (expandedIds.value.includes(id)) {
    expandedIds.value = expandedIds.value.filter(
      value => value !== id
    )
  } else {
    expandedIds.value.push(id)
  }
}

async function handleEpicCreated(epic) {
  message.value = ''
  await loadBacklog(epic?.id)
}

async function handleMoved(result) {
  message.value =
    `Перенесено задач: ${result.taskIds.length}. ` +
    `Спринт: ${result.sprint.name}`

  selectedIds.value = []

  await loadBacklog()
}

watch(
  teamId,
  () => {
    epics.value = []
    expandedIds.value = []
    selectedIds.value = []
    message.value = ''

    loadBacklog()
  },
  { immediate: true }
)
</script>

<template>
  <section class="backlog">

    <h2 class="backlog-title">
      Бэклог команды
    </h2>

    <EpicCreateForm
      v-if="canWrite"
      :key="teamId"
      :team-id="teamId"
      @created="handleEpicCreated"
    />

    <p v-if="message" class="success">
      {{ message }}
    </p>

    <p v-if="loading" class="ui-muted">
      Загрузка бэклога...
    </p>

    <div v-else-if="error">

      <p class="ui-error">{{ error }}</p>

      <button
        type="button"
        class="ui-btn ui-btn--secondary"
        @click="loadBacklog()"
      >
        Повторить загрузку
      </button>

    </div>

    <template v-else>

      <div v-if="!epics.length" class="ui-empty">
        В бэклоге пока нет больших задач.

        <template v-if="canWrite">
          Создайте первую большую задачу.
        </template>
      </div>

      <EpicRow
        v-for="epic in epics"
        :key="epic.id"
        v-model="selectedIds"
        :epic="epic"
        :can-write="canWrite"
        :expanded="expandedIds.includes(epic.id)"
        @toggle="toggleEpic(epic.id)"
      />

      <div
        v-if="epics.length && canMove"
        class="backlog-footer"
      >

        <span>
          Выбрано задач: {{ selectedIds.length }}
        </span>

        <MoveToSprint
          :team-id="teamId"
          :task-ids="selectedIds"
          @moved="handleMoved"
        />

        <button
          v-if="selectedIds.length"
          type="button"
          class="ui-btn ui-btn--secondary"
          @click="selectedIds = []"
        >
          Снять выбор
        </button>

      </div>

    </template>

  </section>
</template>

<style scoped>
.backlog {
  width: 100%;
}

.backlog-title {
  color: #536B43;
  font-size: 20px;
  margin: 0 0 20px;
}

.backlog-footer {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 15px;
  margin-top: 20px;
  color: #777;
  font-size: 14px;
}

.success {
  padding: 12px;
  background: #e4f2e6;
  color: #2e7d32;
  border-radius: 5px;
  margin-bottom: 15px;
}
</style>