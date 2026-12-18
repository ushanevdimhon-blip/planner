<script setup>
import { ref, onMounted } from 'vue'

defineProps({ title: { type: String, required: true } })
defineEmits(['close'])
const dialog = ref(null)
onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" @cancel.prevent="$emit('close')">
    <h3>{{ title }}</h3>
    <slot />
  </dialog>
</template>

<style scoped>
dialog { width: min(440px, 92vw); margin: auto; padding: 22px; color: var(--c-text); background: var(--c-card); border: 1px solid var(--c-border); border-radius: 12px; }
dialog::backdrop { background: rgba(0, 0, 0, 0.4); }
h3 { margin: 0 0 14px; font-size: 18px; }
</style>
