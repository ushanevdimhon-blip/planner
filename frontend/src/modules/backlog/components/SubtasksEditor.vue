<script setup>
import { ref } from 'vue'

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => []
  },
  disabled: Boolean
})

const emit = defineEmits(['update:modelValue'])

const name = ref('')
const error = ref('')
let nextKey = 0

function addSubtask() {
  error.value = ''

  const value = name.value.trim()

  if (!value) {
    error.value = 'Введите название подзадачи'
    return
  }

  emit('update:modelValue', [
    ...props.modelValue,
    {
      key: `draft-${++nextKey}`,
      id: null,
      name: value,
      is_done: false,
      saved_done: false
    }
  ])

  name.value = ''
}

function toggle(index, checked) {
  emit(
    'update:modelValue',
    props.modelValue.map((item, i) =>
      i === index
        ? { ...item, is_done: checked }
        : item
    )
  )
}

function removeDraft(index) {
  emit(
    'update:modelValue',
    props.modelValue.filter((_, i) => i !== index)
  )
}
</script>

<template>
  <section class="subtasks-section">
    <h3>Подзадачи</h3>

    <p v-if="!modelValue.length" class="empty">
      Подзадач пока нет.
    </p>

    <div
      v-for="(subtask, index) in modelValue"
      :key="subtask.key"
      class="subtask-row"
    >
      <input
        type="checkbox"
        :disabled="disabled"
        :checked="subtask.is_done"
        :aria-label="subtask.name"
        @change="toggle(index, $event.target.checked)"
      />

      <span :class="{ completed: subtask.is_done }">
        {{ subtask.name }}
      </span>

      <button
        v-if="!subtask.id"
        type="button"
        class="remove-btn"
        :disabled="disabled"
        @click="removeDraft(index)"
      >
        Удалить
      </button>
    </div>

    <div class="add-row">
      <input
        v-model="name"
        type="text"
        maxlength="200"
        placeholder="Текст подзадачи"
        :disabled="disabled"
        @keydown.enter.prevent="addSubtask"
      />

      <button
        type="button"
        class="ui-btn"
        :disabled="disabled"
        @click="addSubtask"
      >
        Добавить
      </button>
    </div>

    <p v-if="error" class="ui-error">{{ error }}</p>
  </section>
</template>

<style scoped>
.subtasks-section {
  margin-top: 20px;
  padding: 18px;
  border: 1px solid #ddd;
  border-radius: 6px;
}

h3 {
  color: #536B43;
  font-size: 16px;
  margin: 0 0 15px;
}

.empty {
  color: #888;
  font-size: 14px;
}

.subtask-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid #eee;
}

.subtask-row input {
  accent-color: #536B43;
}

.subtask-row span {
  flex: 1;
}

.completed {
  text-decoration: line-through;
  color: #888;
}

.add-row {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.add-row input {
  flex: 1;
  min-width: 0;
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 5px;
}

.remove-btn {
  color: #c0392b;
  border: none;
  background: transparent;
  cursor: pointer;
}
</style>