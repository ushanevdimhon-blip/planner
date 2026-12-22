<script setup>
defineProps({
  task: { type: Object, required: true },
  assignee: { type: String, default: '' },
  fields: { type: Array, required: true },
  first: Boolean,
  last: Boolean,
  busy: Boolean,
  canMove: Boolean,
  canRemove: Boolean,
})
defineEmits(['shift', 'remove'])

const PRIORITY = { low: 'Низкий', medium: 'Средний', high: 'Высокий' }
</script>

<template>
  <article class="card" :class="{ busy, draggable: canMove && !busy }" :data-id="task.id">
    <h4>{{ task.name }}</h4>
    <dl>
      <template v-if="fields.includes('assignee')">
        <dt>Ответственный</dt><dd>{{ assignee || 'не назначен' }}</dd>
      </template>
      <template v-if="fields.includes('priority')">
        <dt>Приоритет</dt><dd>{{ PRIORITY[task.priority] }}</dd>
      </template>
    </dl>
    <ul v-if="fields.includes('tags') && task.tags" class="tags">
      <li v-for="tag in task.tags.split(',')" :key="tag">{{ tag.trim() }}</li>
    </ul>
    <footer v-if="canMove || canRemove">
      <template v-if="canMove">
        <button :disabled="first || busy" aria-label="Переместить влево" @click="$emit('shift', -1)">←</button>
        <button :disabled="last || busy" aria-label="Переместить вправо" @click="$emit('shift', 1)">→</button>
      </template>
      <button v-if="canRemove" class="remove" :disabled="busy" @click="$emit('remove')">Убрать из спринта</button>
    </footer>
  </article>
</template>

<style scoped>
.card { display: flex; flex-direction: column; min-height: 150px; padding: 14px; background: #fffdf9; border: 1px solid var(--c-border); border-radius: 8px; }
.draggable { cursor: grab; }
.busy { opacity: 0.55; }
h4 { margin: 0 0 10px; font-size: 15px; overflow-wrap: anywhere; }
dl { display: grid; grid-template-columns: auto 1fr; gap: 2px 6px; margin: 0; font-size: 12px; }
dt { color: var(--c-muted); }
dd { margin: 0; }
.tags { display: flex; flex-wrap: wrap; gap: 4px; padding: 0; margin: 8px 0 0; list-style: none; font-size: 11px; }
.tags li { padding: 1px 7px; background: var(--c-head-row); border-radius: 10px; }
footer { display: flex; flex-wrap: wrap; gap: 4px; margin-top: auto; padding-top: 12px; }
button { padding: 2px 8px; font: inherit; font-size: 12px; color: var(--c-header); background: transparent; border: 1px solid var(--c-border); border-radius: 6px; cursor: pointer; }
button:disabled { opacity: 0.35; cursor: default; }
.remove { margin-left: auto; }
</style>
