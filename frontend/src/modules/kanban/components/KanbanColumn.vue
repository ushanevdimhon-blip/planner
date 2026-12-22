<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import Sortable from 'sortablejs'

const props = defineProps({
  status: { type: String, required: true },
  title: { type: String, required: true },
  color: { type: String, default: '#ebdfcb' },
  count: { type: Number, required: true },
  disabled: Boolean,
})
const emit = defineEmits(['drop'])
const list = ref(null)
let sortable = null
let nextSibling = null // где карточка стояла до перетаскивания

onMounted(() => {
  sortable = Sortable.create(list.value, {
    group: 'kanban',
    sort: false,
    animation: 150,
    draggable: '.draggable',
    disabled: props.disabled,
    onStart({ item }) {
      nextSibling = item.nextSibling
    },
    onEnd({ item, from, to }) {
      if (from === to) return
      // Возвращаем DOM как было: переставлять карточки должен Vue по данным
      from.insertBefore(item, nextSibling)
      emit('drop', Number(item.dataset.id), to.dataset.status)
    },
  })
})
watch(() => props.disabled, (v) => sortable?.option('disabled', v))
onUnmounted(() => sortable?.destroy())
</script>

<template>
  <section class="column" :style="{ borderColor: color }">
    <h3 :style="{ background: color }">{{ title }} <span>{{ count }}</span></h3>
    <div ref="list" class="list" :data-status="status">
      <slot />
    </div>
  </section>
</template>

<style scoped>
.column { display: flex; flex-direction: column; min-width: 190px; background: var(--c-card); border: 1px solid var(--c-border); border-radius: 10px; }
h3 { display: flex; justify-content: space-between; margin: 0; padding: 10px 12px; font-size: 13px; color: #2e3a26; border-radius: 9px 9px 0 0; }
h3 span { opacity: 0.7; }
.list { display: flex; flex-direction: column; gap: 8px; flex: 1; min-height: 50vh; padding: 8px; }
</style>
