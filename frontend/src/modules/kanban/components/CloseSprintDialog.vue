<script setup>
import { ref } from 'vue'
import { toISODate, addDays } from '@/core/dates'
import BaseDialog from './BaseDialog.vue'
import SprintFields from './SprintFields.vue'

const props = defineProps({
  sprint: { type: Object, required: true },
  openTasks: { type: Array, required: true },
})
const emit = defineEmits(['confirm', 'close'])

const moveTo = ref('backlog') // по умолчанию «Вернуть в бэклог»
const start = addDays(new Date(`${props.sprint.end_date}T00:00:00`), 1)
const next = ref({ name: '', start_date: toISODate(start), end_date: toISODate(addDays(start, 13)) })

function submit() {
  const move_to = props.openTasks.length ? moveTo.value : 'backlog'
  emit('confirm', move_to === 'next' ? { move_to, next_sprint: { ...next.value } } : { move_to })
}
</script>

<template>
  <BaseDialog :title="`Закрыть «${sprint.name}»?`" @close="$emit('close')">
    <form @submit.prevent="submit">
      <template v-if="openTasks.length">
        <p>Незакрытые задачи ({{ openTasks.length }}):</p>
        <ul><li v-for="t in openTasks" :key="t.id">{{ t.name }}</li></ul>
        <label><input v-model="moveTo" type="radio" value="backlog" /> Вернуть в бэклог</label>
        <label><input v-model="moveTo" type="radio" value="next" /> Перенести в следующий спринт</label>
        <SprintFields v-if="moveTo === 'next'" v-model="next" />
      </template>
      <p v-else>Все задачи спринта выполнены.</p>
      <div class="ui-actions">
        <button class="ui-btn">Закрыть спринт</button>
        <button type="button" class="ui-btn ui-btn--secondary" @click="$emit('close')">Отмена</button>
      </div>
    </form>
  </BaseDialog>
</template>

<style scoped>
ul { max-height: 160px; overflow-y: auto; }
label:not(.ui-field) { display: block; margin: 8px 0; }
</style>
