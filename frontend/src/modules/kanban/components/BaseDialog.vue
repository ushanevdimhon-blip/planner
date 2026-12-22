<script setup>
import { ref, onMounted } from 'vue'

defineProps({ title: { type: String, required: true }, wide: Boolean })
defineEmits(['close'])
const dialog = ref(null)
onMounted(() => dialog.value.showModal())
</script>

<template>
  <dialog ref="dialog" :class="{ wide }" @cancel.prevent="$emit('close')">
    <h3>{{ title }}</h3>
    <slot />
  </dialog>
</template>

<style scoped>
dialog { width: min(440px, 92vw); margin: auto; padding: 22px; color: var(--c-text); background: var(--c-card); border: 1px solid var(--c-border); border-radius: 12px; }
dialog.wide { width: min(680px, 94vw); max-height: 90vh; overflow-y: auto; }
dialog::backdrop { background: rgba(0, 0, 0, 0.4); }
h3 { margin: 0 0 14px; font-size: 18px; }
</style>
