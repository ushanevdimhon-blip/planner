<script setup>
defineProps({
  subtasks: {
    type: Array,
    default: () => []
  },
  disabled: Boolean
})

const emit = defineEmits(['toggle'])

function change(subtask, event) {
  const checked = event.target.checked
  event.target.checked = subtask.is_done

  emit('toggle', subtask.id, checked)
}
</script>

<template>
  <section class="subtasks">
    <h3>
      Подзадачи
      ({{ subtasks.filter(s => s.is_done).length }} /
      {{ subtasks.length }})
    </h3>

    <p v-if="!subtasks.length" class="empty">
      Подзадач пока нет.
    </p>

    <label
      v-for="subtask in subtasks"
      :key="subtask.id"
      class="subtask"
    >
      <input
        type="checkbox"
        :checked="subtask.is_done"
        :disabled="disabled"
        @change="change(subtask, $event)"
      />

      <span :class="{ completed: subtask.is_done }">
        {{ subtask.name }}
      </span>
    </label>
  </section>
</template>

<style scoped>
.subtasks {
  padding: 18px;
  border: 1px solid #ddd;
  border-radius: 6px;
  margin-top: 20px;
}

h3 {
  color: #536B43;
  font-size: 16px;
  margin: 0 0 12px;
}

.subtask {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid #eee;
  cursor: pointer;
}

input {
  accent-color: #536B43;
}

.completed {
  text-decoration: line-through;
  color: #888;
}

.empty {
  color: #888;
  font-size: 14px;
}
</style>