<script setup>
import { ref } from 'vue'
import { createEpic } from '../api'

const props = defineProps({
  teamId: {
    type: [String, Number],
    required: true
  }
})

const emit = defineEmits(['created'])

const name = ref('')
const error = ref('')
const saving = ref(false)

async function submit() {
  error.value = ''

  const value = name.value.trim()

  if (!value) {
    error.value = 'Введите название большой задачи'
    return
  }

  if (value.length > 200) {
    error.value = 'Максимальная длина — 200 символов'
    return
  }

  if (saving.value) return

  saving.value = true

  try {
    const epic = await createEpic(props.teamId, {
      name: value
    })

    name.value = ''
    emit('created', epic)
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <form class="epic-form" @submit.prevent="submit">
    <div class="field">
      <input
        v-model="name"
        type="text"
        maxlength="200"
        placeholder="Название большой задачи"
        aria-label="Название большой задачи"
        :disabled="saving"
        @input="error = ''"
      />

      <p v-if="error" class="ui-error">
        {{ error }}
      </p>
    </div>

    <button
      type="submit"
      class="ui-btn"
      :disabled="saving"
    >
      {{ saving ? 'Создаём...' : 'Создать' }}
    </button>
  </form>
</template>

<style scoped>
.epic-form {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 24px;
}

.field {
  flex: 1;
}

.field input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ccc;
  border-radius: 6px;
  box-sizing: border-box;
  background: #fff;
  font-size: 14px;
}

.field input:focus {
  outline: none;
  border-color: #6FBF3E;
}

.ui-error {
  margin-top: 8px;
}
</style>