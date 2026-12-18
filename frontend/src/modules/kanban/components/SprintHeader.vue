<script setup>
import { ref } from 'vue'
import { formatDate } from '@/core/format'
import { toISODate, addDays } from '@/core/dates'
import BaseDialog from './BaseDialog.vue'
import SprintFields from './SprintFields.vue'

defineProps({ sprint: { type: Object, default: null }, canManage: Boolean })
const emit = defineEmits(['create', 'close'])

const creating = ref(false)
const draft = ref({})

function openCreate() {
  const today = new Date()
  draft.value = { name: '', start_date: toISODate(today), end_date: toISODate(addDays(today, 13)) }
  creating.value = true
}
function submit() {
  emit('create', { ...draft.value })
  creating.value = false
}
</script>

<template>
  <header class="sprint">
    <div v-if="sprint">
      <h2>{{ sprint.name }}</h2>
      <p>{{ formatDate(sprint.start_date) }} – {{ formatDate(sprint.end_date) }}</p>
    </div>
    <h2 v-else>Активного спринта нет</h2>

    <template v-if="canManage">
      <button v-if="sprint" class="ui-btn ui-btn--secondary" @click="$emit('close')">Закрыть спринт</button>
      <button v-else class="ui-btn" @click="openCreate">Создать спринт</button>
    </template>

    <BaseDialog v-if="creating" title="Новый спринт" @close="creating = false">
      <form @submit.prevent="submit">
        <SprintFields v-model="draft" />
        <div class="ui-actions">
          <button class="ui-btn">Создать спринт</button>
          <button type="button" class="ui-btn ui-btn--secondary" @click="creating = false">Отмена</button>
        </div>
      </form>
    </BaseDialog>
  </header>
</template>

<style scoped>
.sprint { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
h2 { margin: 0; font-size: 18px; color: var(--c-header); }
p { margin: 2px 0 0; font-size: 13px; color: var(--c-muted); }
</style>
