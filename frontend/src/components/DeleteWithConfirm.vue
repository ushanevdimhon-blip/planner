<script setup>
import { ref } from 'vue'

// Кнопка «Удалить» с окном подтверждения. action — функция, которая удаляет (возвращает Promise).
const props = defineProps({
  label: { type: String, default: 'Удалить' },
  title: { type: String, required: true },
  message: { type: String, required: true },
  action: { type: Function, required: true },
})
const emit = defineEmits(['deleted'])

const dialog = ref(null)
const busy = ref(false)
const error = ref('')

function open() {
  error.value = ''
  dialog.value.showModal()
}
function close() {
  if (!busy.value) dialog.value.close()
}

async function confirm() {
  busy.value = true
  error.value = ''
  try {
    await props.action()
    dialog.value.close()
    emit('deleted')
  } catch (e) {
    // На бэкенде пока может не быть маршрута удаления: объясняем это понятным текстом
    error.value = [404, 405].includes(e.status)
      ? 'Сервер не смог удалить: объект не найден или удаление ещё не поддерживается бэкендом.'
      : e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <button type="button" class="del-btn" @click="open">{{ label }}</button>

  <dialog ref="dialog" @cancel.prevent="close">
    <h3>{{ title }}</h3>
    <p>{{ message }}</p>
    <p class="warn">Это действие нельзя отменить.</p>
    <p v-if="error" class="err" role="alert">{{ error }}</p>
    <div class="actions">
      <button type="button" class="ok" :disabled="busy" @click="confirm">{{ busy ? 'Удаляю…' : 'Да, удалить' }}</button>
      <button type="button" class="cancel" :disabled="busy" @click="close">Отмена</button>
    </div>
  </dialog>
</template>

<style scoped>
.del-btn { display: inline-block; padding: 9px 18px; font: inherit; font-size: 14px; font-weight: bold; color: var(--c-danger); background: transparent; border: 1px solid var(--c-danger); border-radius: 8px; cursor: pointer; }
.del-btn:hover { background: rgba(184, 58, 44, 0.08); }
dialog { width: min(440px, 92vw); margin: auto; padding: 22px; color: var(--c-text); background: var(--c-card); border: 1px solid var(--c-border); border-radius: 12px; }
dialog::backdrop { background: rgba(0, 0, 0, 0.4); }
h3 { margin: 0 0 10px; font-size: 18px; }
p { margin: 0 0 10px; font-size: 14px; }
.warn { font-weight: bold; color: var(--c-danger); }
.err { padding: 8px 12px; color: var(--c-danger); background: #fbeae7; border-radius: 6px; }
.actions { display: flex; gap: 10px; margin-top: 14px; }
.actions button { padding: 9px 18px; font: inherit; font-size: 14px; font-weight: bold; border-radius: 8px; cursor: pointer; }
.ok { color: #fff; background: var(--c-danger); border: 1px solid var(--c-danger); }
.cancel { color: var(--c-header); background: transparent; border: 1px solid var(--c-header); }
button:disabled { opacity: 0.5; cursor: default; }
</style>
