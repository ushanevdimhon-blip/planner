<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useNotificationsStore } from '../stores/notifications.store'
import { formatDateTime } from '../format'

const store = useNotificationsStore()
const open = ref(false)
const root = ref(null)

const badge = computed(() => (store.unread > 99 ? '99+' : String(store.unread)))
const latest = computed(() => store.items.slice(0, 8))

const onDocClick = (e) => { if (open.value && !root.value?.contains(e.target)) open.value = false }
const onKey = (e) => { if (e.key === 'Escape') open.value = false }

onMounted(() => {
  store.start()
  document.addEventListener('click', onDocClick)
  document.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => {
  store.stop()
  document.removeEventListener('click', onDocClick)
  document.removeEventListener('keydown', onKey)
})
</script>

<template>
  <div ref="root" class="bell">
    <button class="btn" :aria-label="`Уведомления, непрочитанных: ${store.unread}`" :aria-expanded="open" @click="open = !open">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" /><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
      </svg>
      <span v-if="store.unread" class="badge">{{ badge }}</span>
    </button>

    <div v-if="open" class="menu" role="dialog" aria-label="Уведомления">
      <header>
        <strong>Уведомления</strong>
        <button class="link" :disabled="!store.unread" @click="store.markAll()">Отметить все прочитанными</button>
      </header>

      <p v-if="store.error" class="hint err">{{ store.error }}</p>
      <ul v-if="latest.length">
        <li v-for="n in latest" :key="n.id" :class="{ new: n.status === 'new' }">
          <button class="item" @click="store.markOne(n.id)">
            <span class="text">{{ n.text }}</span>
            <time>{{ formatDateTime(n.created_at) }}</time>
          </button>
        </li>
      </ul>
      <p v-else class="hint">Уведомлений пока нет.</p>

      <footer>
        <RouterLink to="/notifications" @click="open = false">Все уведомления</RouterLink>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.bell { position: relative; }
.btn { position: relative; display: flex; padding: 6px; color: var(--c-page); background: none; border: 0; border-radius: 8px; cursor: pointer; opacity: 0.85; }
.btn:hover { opacity: 1; background: rgba(255, 255, 255, 0.12); }
.badge { position: absolute; top: 0; right: 0; min-width: 18px; padding: 0 5px; font-size: 11px; font-weight: bold; line-height: 18px; text-align: center; color: #fff; background: #d6452f; border-radius: 9px; }
.menu { position: absolute; right: 0; top: calc(100% + 8px); z-index: 50; width: 360px; max-width: 92vw; color: var(--c-text); background: var(--c-card); border: 1px solid var(--c-border); border-radius: 10px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18); }
header, footer { display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; font-size: 13px; }
header { border-bottom: 1px solid var(--c-border); }
footer { justify-content: center; border-top: 1px solid var(--c-border); }
footer a { color: var(--c-header); font-weight: bold; text-decoration: none; }
ul { max-height: 360px; padding: 0; margin: 0; overflow-y: auto; list-style: none; }
li { border-bottom: 1px solid var(--c-border); }
li:last-child { border-bottom: 0; }
li.new { background: #f3f7ec; }
.item { display: block; width: 100%; padding: 10px 14px; font: inherit; text-align: left; color: inherit; background: none; border: 0; cursor: pointer; }
.item:hover { background: rgba(83, 107, 67, 0.08); }
li.new .text { font-weight: bold; }
.text { display: block; font-size: 13px; overflow-wrap: anywhere; }
time { display: block; margin-top: 3px; font-size: 12px; color: var(--c-muted); }
.link { padding: 0; font: inherit; font-size: 12px; color: var(--c-header); background: none; border: 0; cursor: pointer; text-decoration: underline; }
.link:disabled { opacity: 0.4; cursor: default; text-decoration: none; }
.hint { padding: 16px 14px; margin: 0; font-size: 13px; color: var(--c-muted); }
.err { color: #b83a2c; }
</style>
