<script setup>
import { ref, computed, onMounted } from 'vue'
import { USE_MOCK } from '@/core/config'
import { addTest } from '../api/mock'
import { useNotificationsStore } from '../stores/notifications.store'
import { formatDateTime } from '../format'

const store = useNotificationsStore()
const onlyUnread = ref(false)

const shown = computed(() => (onlyUnread.value ? store.items.filter((n) => n.status === 'new') : store.items))

async function setFilter(value) {
  onlyUnread.value = value
  if (value) await store.loadAllUnread()
}
onMounted(() => store.refresh())
</script>

<template>
  <div class="page-notifications">
    <div class="top">
      <h2>Уведомления</h2>
      <button class="ui-btn ui-btn--secondary" :disabled="!store.unread" @click="store.markAll()">Отметить все прочитанными</button>
    </div>

    <div class="tabs">
      <button :class="{ active: !onlyUnread }" @click="setFilter(false)">Все</button>
      <button :class="{ active: onlyUnread }" @click="setFilter(true)">Непрочитанные ({{ store.unread }})</button>
      <button v-if="USE_MOCK" class="test" @click="store.push(addTest())">Тест: прислать уведомление</button>
    </div>

    <p v-if="store.error" class="ui-error" role="alert">{{ store.error }}</p>
    <p v-if="store.loading && !store.items.length" class="ui-muted">Загружаю…</p>

    <ul v-if="shown.length" class="list">
      <li v-for="n in shown" :key="n.id" :class="{ new: n.status === 'new' }">
        <div>
          <p class="text">{{ n.text }}</p>
          <time>{{ formatDateTime(n.created_at) }}</time>
        </div>
        <button v-if="n.status === 'new'" class="ui-btn ui-btn--secondary" @click="store.markOne(n.id)">Прочитано</button>
      </li>
    </ul>
    <p v-else-if="!store.loading" class="ui-empty">{{ onlyUnread ? 'Непрочитанных уведомлений нет.' : 'Уведомлений пока нет.' }}</p>

    <button v-if="store.hasMore && !onlyUnread" class="ui-btn ui-btn--secondary more" :disabled="store.loading" @click="store.loadMore()">Показать ещё</button>
  </div>
</template>

<style scoped>
.page-notifications { display: flex; flex-direction: column; gap: 14px; }
.top { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
h2 { margin: 0; font-size: 22px; color: var(--c-header); }
.tabs { display: flex; gap: 8px; flex-wrap: wrap; }
.tabs button { padding: 6px 14px; font: inherit; font-size: 14px; color: var(--c-text); background: #fff; border: 1px solid var(--c-border); border-radius: 8px; cursor: pointer; }
.tabs button.active { color: #fff; background: var(--c-header); border-color: var(--c-header); }
.tabs .test { margin-left: auto; font-size: 12px; color: var(--c-muted); }
.list { display: flex; flex-direction: column; gap: 8px; padding: 0; margin: 0; list-style: none; }
.list li { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 12px 16px; background: var(--c-card); border: 1px solid var(--c-border); border-radius: 10px; }
.list li.new { background: #f3f7ec; border-left: 4px solid var(--c-accent); }
.text { margin: 0; font-size: 14px; overflow-wrap: anywhere; }
li.new .text { font-weight: bold; }
time { display: block; margin-top: 4px; font-size: 12px; color: var(--c-muted); }
.more { align-self: center; }
.ui-error { margin: 0; }
</style>
