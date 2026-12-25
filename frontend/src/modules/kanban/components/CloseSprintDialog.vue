<script setup>
import { ref } from 'vue'
import BaseDialog from './BaseDialog.vue'

const props = defineProps({
  sprint: { type: Object, required: true },
  openTasks: { type: Array, required: true },
})
const emit = defineEmits(['confirm', 'close'])

const moveTo = ref('backlog') // по умолчанию «Вернуть в бэклог»

function submit() {
  emit('confirm', { move_to: props.openTasks.length ? moveTo.value : 'backlog' })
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
        <p v-if="moveTo === 'next'" class="hint">Если следующего спринта ещё нет, он создастся автоматически на 7 дней.</p>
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
.hint { font-size: 13px; color: var(--c-muted); }
ul { max-height: 160px; overflow-y: auto; }
label:not(.ui-field) { display: block; margin: 8px 0; }
</style>
