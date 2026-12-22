<script setup>
import { useRoute } from 'vue-router'
import TaskTable from './TaskTable.vue'

const route = useRoute()

defineProps({
  epic: {
    type: Object,
    required: true
  },
  expanded: Boolean,
  canWrite: Boolean,
  modelValue: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits([
  'toggle',
  'update:modelValue'
])
</script>

<template>
  <section class="epic">

    <button
      type="button"
      class="epic-header"
      :aria-expanded="expanded"
      @click="emit('toggle')"
    >
      <span class="arrow">
        {{ expanded ? '▼' : '▶' }}
      </span>

      <span class="epic-name">
        {{ epic.name }}
      </span>

      <span class="task-count">
        Задач: {{ epic.tasks.length }}
      </span>
    </button>

    <div v-if="expanded" class="epic-content">

      <TaskTable
        :tasks="epic.tasks"
        :model-value="modelValue"
        @update:model-value="emit('update:modelValue', $event)"
      />

      <!-- Создание задачи доступно только тимлиду -->
      <div v-if="canWrite" class="epic-actions">
        <RouterLink
          :to="{
            name: 'task-create',
            params: { id: route.params.id },
            query: { epicId: epic.id }
          }"
          class="ui-btn"
        >
          + Создать задачу
        </RouterLink>
      </div>

    </div>

  </section>
</template>

<style scoped>
.epic {
  border: 1px solid #d5d9cd;
  border-radius: 6px;
  overflow: hidden;
  margin-bottom: 12px;
}

.epic-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 15px;
  width: 100%;
  background: #e9eddf;
  border: none;
  color: #394d2d;
  font-size: 15px;
  text-align: left;
  cursor: pointer;
}

.epic-header:hover {
  background: #dce5d2;
}

.epic-name {
  font-weight: 600;
  flex: 1;
}

.arrow {
  font-size: 12px;
}

.task-count {
  font-size: 13px;
  color: #66745e;
}

.epic-content {
  background: #fff;
}

.epic-actions {
  display: flex;
  padding: 15px;
}
</style>