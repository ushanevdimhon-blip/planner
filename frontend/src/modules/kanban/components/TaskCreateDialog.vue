<script setup>
import { reactive } from 'vue'
import BaseDialog from './BaseDialog.vue'

defineProps({ members: { type: Array, required: true } })
const emit = defineEmits(['create', 'close'])

const form = reactive({ name: '', description: '', priority: 'medium', assignee_id: null, tags: '' })

function submit() {
  emit('create', {
    name: form.name.trim(),
    description: form.description.trim() || null,
    priority: form.priority,
    assignee_id: form.assignee_id,
    deadline: null,
    tags: form.tags.split(',').map((t) => t.trim()).filter(Boolean).join(',') || null,
  })
}
</script>

<template>
  <BaseDialog title="Новая задача" @close="$emit('close')">
    <form @submit.prevent="submit">
      <div class="grid">
        <label class="ui-field wide">Название
          <input v-model="form.name" class="ui-input" maxlength="200" required />
        </label>
        <label class="ui-field wide">Описание
          <textarea v-model="form.description" class="ui-input" />
        </label>
        <label class="ui-field wide">Приоритет
          <select v-model="form.priority" class="ui-input">
            <option value="low">Низкий</option>
            <option value="medium">Средний</option>
            <option value="high">Высокий</option>
          </select>
        </label>
        <label class="ui-field wide">Ответственный
          <select v-model="form.assignee_id" class="ui-input">
            <option :value="null">Не назначен</option>
            <option v-for="m in members" :key="m.user_id" :value="m.user_id">{{ m.last_name }} {{ m.first_name }}</option>
          </select>
        </label>
        <label class="ui-field wide">Теги (через запятую)
          <input v-model="form.tags" class="ui-input" placeholder="frontend, api" />
        </label>
      </div>
      <div class="ui-actions">
        <button class="ui-btn">Создать задачу</button>
        <button type="button" class="ui-btn ui-btn--secondary" @click="$emit('close')">Отмена</button>
      </div>
    </form>
  </BaseDialog>
</template>

<style scoped>
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.wide { grid-column: 1 / -1; }
</style>
