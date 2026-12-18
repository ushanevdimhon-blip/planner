<script setup>
// Поля спринта: используются при создании и при переносе задач в следующий спринт
const sprint = defineModel({ type: Object, required: true })
</script>

<template>
  <div class="fields">
    <label class="ui-field name">Название
      <input v-model.trim="sprint.name" class="ui-input" maxlength="100" required />
    </label>
    <label class="ui-field">Начало
      <input v-model="sprint.start_date" class="ui-input" type="date" required />
    </label>
    <label class="ui-field">Окончание
      <input v-model="sprint.end_date" class="ui-input" type="date" :min="sprint.start_date" required />
    </label>
  </div>
</template>

<style scoped>
.fields { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.name { grid-column: 1 / -1; }
</style>
