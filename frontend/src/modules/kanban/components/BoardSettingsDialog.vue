<script setup>
import { ref } from 'vue'
import BaseDialog from './BaseDialog.vue'

const props = defineProps({ fields: { type: Array, required: true } })
const emit = defineEmits(['save', 'close'])

const OPTIONS = [
  { value: 'assignee', label: 'Ответственный' },
  { value: 'tags', label: 'Теги' },
  { value: 'priority', label: 'Приоритет' },
]
const selected = ref([...props.fields])
</script>

<template>
  <BaseDialog title="Настроить теги и поля" @close="$emit('close')">
    <p>Что показывать на карточке:</p>
    <label v-for="o in OPTIONS" :key="o.value">
      <input v-model="selected" type="checkbox" :value="o.value" /> {{ o.label }}
    </label>
    <div class="ui-actions">
      <button class="ui-btn" @click="$emit('save', [...selected])">Сохранить</button>
      <button class="ui-btn ui-btn--secondary" @click="$emit('close')">Отмена</button>
    </div>
  </BaseDialog>
</template>

<style scoped>
label { display: block; margin: 8px 0; }
</style>
