<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getSchedule, saveSlots } from '@/modules/schedule/api'
import { HOURS, DAY_NAMES, pad, toISODate, startOfWeek, addDays, formatWeekRange } from '@/core/dates'

const ROLE_LABELS = { curator: 'Куратор', customer: 'Заказчик', student: 'Студент' }
// Кураторы и заказчики идут первыми, затем студенты
const ROLE_ORDER = { curator: 0, customer: 0, student: 1 }

const auth = useAuthStore()
const myId = computed(() => auth.user?.id ?? null)

const weekStart = ref(startOfWeek(new Date()))
const dayIndex = ref((new Date().getDay() + 6) % 7) // сегодняшний день недели

const participants = ref([])
const slotsByUser = ref({}) // id -> Set слотов, как на сервере
const mine = ref(new Set()) // мои слоты с несохранёнными правками
const saved = ref(new Set()) // мои слоты, как они сохранены

const loading = ref(true)
const saving = ref(false)
const error = ref('')
const saveError = ref('')
const saveMessage = ref('')

const todayISO = toISODate(new Date())
const weekLabel = computed(() => formatWeekRange(weekStart.value))
const weekDates = computed(() => Array.from({ length: 7 }, (_, i) => addDays(weekStart.value, i)))
const dayISO = computed(() => toISODate(weekDates.value[dayIndex.value]))

const sortedParticipants = computed(() =>
  [...participants.value].sort((a, b) => (ROLE_ORDER[a.role] ?? 1) - (ROLE_ORDER[b.role] ?? 1)),
)
const hasMyRow = computed(() => participants.value.some((p) => p.id === myId.value))

const dirty = computed(() => {
  if (mine.value.size !== saved.value.size) return true
  for (const s of mine.value) if (!saved.value.has(s)) return true
  return false
})

const slotKey = (hour) => `${dayISO.value}T${pad(hour)}:00`

function isFree(p, key) {
  return p.id === myId.value ? mine.value.has(key) : !!slotsByUser.value[p.id]?.has(key)
}
const freeCount = (hour) => participants.value.filter((p) => isFree(p, slotKey(hour))).length
const allFree = (hour) => participants.value.length > 0 && freeCount(hour) === participants.value.length

function initMine() {
  saved.value = new Set(slotsByUser.value[myId.value] || [])
  mine.value = new Set(saved.value)
}

async function load() {
  loading.value = true
  error.value = ''
  saveMessage.value = ''
  saveError.value = ''
  try {
    const data = await getSchedule(toISODate(weekStart.value))
    participants.value = data.participants
    const map = {}
    for (const p of data.participants) map[p.id] = new Set(data.slots[p.id] || [])
    slotsByUser.value = map
    initMine()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

// Пользователь загружается параллельно со страницей
watch(myId, () => {
  if (!dirty.value) initMine()
})

function shiftWeek(n) {
  weekStart.value = addDays(weekStart.value, 7 * n)
  load()
}

function goToday() {
  weekStart.value = startOfWeek(new Date())
  dayIndex.value = (new Date().getDay() + 6) % 7
  load()
}

// Отметка времени: клик или протягивание мышью по своей строке
let painting = null // true — отмечаем свободным, false — снимаем, null — не рисуем
function apply(key) {
  if (painting) mine.value.add(key)
  else mine.value.delete(key)
}
function startPaint(hour) {
  const key = slotKey(hour)
  painting = !mine.value.has(key)
  apply(key)
}
function paint(hour) {
  if (painting !== null) apply(slotKey(hour))
}
const stopPaint = () => {
  painting = null
}

onMounted(() => {
  window.addEventListener('mouseup', stopPaint)
  load()
})
onBeforeUnmount(() => window.removeEventListener('mouseup', stopPaint))

function reset() {
  mine.value = new Set(saved.value)
  saveMessage.value = ''
  saveError.value = ''
}

async function save() {
  saving.value = true
  saveMessage.value = ''
  saveError.value = ''
  try {
    await saveSlots(toISODate(weekStart.value), [...mine.value].sort())
    saved.value = new Set(mine.value)
    saveMessage.value = 'Сохранено'
  } catch (e) {
    saveError.value = e.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="page-head">
    <h1>Расписание</h1>
    <div class="week-nav">
      <button type="button" class="ui-btn ui-btn--secondary" :disabled="dirty" title="Предыдущая неделя" @click="shiftWeek(-1)">←</button>
      <span class="week-label">{{ weekLabel }}</span>
      <button type="button" class="ui-btn ui-btn--secondary" :disabled="dirty" title="Следующая неделя" @click="shiftWeek(1)">→</button>
      <button type="button" class="ui-btn ui-btn--secondary" :disabled="dirty" @click="goToday">Сегодня</button>
    </div>
  </div>

  <div class="day-tabs">
    <button
      v-for="(d, i) in weekDates"
      :key="i"
      type="button"
      class="day"
      :class="{ active: i === dayIndex, today: toISODate(d) === todayISO }"
      @click="dayIndex = i"
    >
      <span class="day-name">{{ DAY_NAMES[i] }}</span>
      <span class="day-num">{{ d.getDate() }}</span>
    </button>
  </div>

  <p v-if="loading" class="ui-muted">Загрузка...</p>
  <p v-else-if="error" class="ui-error">{{ error }}</p>
  <div v-else-if="!participants.length" class="ui-empty">
    Расписание доступно участникам команды. Когда вы вступите в команду, здесь появится свободное время
    куратора, заказчика и других студентов.
  </div>

  <template v-else>
    <p class="hint">
      <template v-if="hasMyRow">
        Отметьте время, когда вы свободны: нажмите на клетку в своей строке или проведите по ней мышью.
      </template>
      <template v-else>Вы просматриваете расписание команды: отмечать своё время могут только участники.</template>
      Зелёным показано свободное время; в нижней строке видно, сколько человек свободны в каждый час.
    </p>

    <div class="grid-wrap">
      <table class="grid">
        <thead>
          <tr>
            <th class="name-col">Участник</th>
            <th v-for="h in HOURS" :key="h">{{ pad(h) }}:00</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in sortedParticipants" :key="p.id" :class="{ me: p.id === myId }">
            <th class="name-col">
              <span class="pname">{{ p.full_name }}<template v-if="p.id === myId"> (вы)</template></span>
              <span class="prole">{{ ROLE_LABELS[p.role] }}</span>
            </th>
            <td
              v-for="h in HOURS"
              :key="h"
              class="cell"
              :class="{ free: isFree(p, slotKey(h)), editable: p.id === myId }"
              @mousedown.prevent="p.id === myId && startPaint(h)"
              @mouseenter="p.id === myId && paint(h)"
            ></td>
          </tr>
          <tr class="all-row">
            <th class="name-col"><span class="pname">Свободны все</span></th>
            <td v-for="h in HOURS" :key="h" class="count" :class="{ all: allFree(h) }">
              {{ freeCount(h) }}/{{ participants.length }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <p v-if="saveError" class="ui-error">{{ saveError }}</p>

    <div v-if="hasMyRow" class="ui-actions">
      <button type="button" class="ui-btn" :disabled="!dirty || saving" @click="save">
        {{ saving ? 'Сохраняем...' : 'Сохранить' }}
      </button>
      <button type="button" class="ui-btn ui-btn--secondary" :disabled="!dirty || saving" @click="reset">
        Отменить изменения
      </button>
      <span v-if="dirty" class="status warn">Есть несохранённые изменения</span>
      <span v-else-if="saveMessage" class="status ok">{{ saveMessage }}</span>
    </div>
  </template>
</template>

<style scoped>
.week-nav {
  display: flex;
  align-items: center;
  gap: 8px;
}
.week-label {
  min-width: 170px;
  text-align: center;
  font-weight: bold;
}

.day-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.day {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 60px;
  padding: 6px 12px;
  color: var(--c-text);
  background: var(--c-card);
  border: 1px solid var(--c-border);
  border-radius: 8px;
  font-family: inherit;
  cursor: pointer;
}
.day-name {
  font-size: 12px;
  color: var(--c-muted);
}
.day-num {
  font-size: 16px;
  font-weight: bold;
}
.day.today {
  border-color: var(--c-accent);
  border-width: 2px;
}
.day.active {
  color: var(--c-page);
  background: var(--c-header);
  border-color: var(--c-header);
}
.day.active .day-name {
  color: var(--c-page);
}

.hint {
  margin: 0 0 12px;
  font-size: 13px;
  line-height: 1.5;
  color: var(--c-muted);
}

.grid-wrap {
  overflow-x: auto;
  background: var(--c-card);
  border: 1px solid var(--c-border);
  border-radius: 10px;
}
.grid {
  width: 100%;
  border-collapse: collapse;
  user-select: none;
}
.grid th,
.grid td {
  border-bottom: 1px solid var(--c-border);
  border-left: 1px solid var(--c-border);
}
.grid thead th {
  padding: 8px 4px;
  font-size: 12px;
  font-weight: bold;
  color: var(--c-muted);
  background: var(--c-head-row);
}
.grid tr:last-child th,
.grid tr:last-child td {
  border-bottom: 0;
}

.name-col {
  position: sticky;
  left: 0;
  min-width: 150px;
  padding: 8px 12px;
  text-align: left;
  background: var(--c-card);
  border-left: 0 !important;
}
.grid thead .name-col {
  background: var(--c-head-row);
}
.pname {
  display: block;
  font-size: 14px;
  font-weight: bold;
}
.prole {
  display: block;
  font-size: 11px;
  font-weight: normal;
  color: var(--c-muted);
}
tr.me .name-col,
tr.me .cell {
  background-color: #f1e6d0;
}

.cell {
  min-width: 50px;
  height: 38px;
}
.cell.free {
  background-color: rgba(83, 107, 67, 0.55);
}
tr.me .cell.free {
  background-color: var(--c-accent);
}
.cell.editable {
  cursor: pointer;
}
.cell.editable:hover {
  outline: 2px solid var(--c-header);
  outline-offset: -2px;
}

.all-row .name-col,
.all-row .count {
  background: var(--c-head-row);
}
.count {
  font-size: 12px;
  text-align: center;
  color: var(--c-muted);
}
.count.all {
  font-weight: bold;
  color: var(--c-on-accent);
  background: var(--c-accent);
}

.status {
  align-self: center;
  font-size: 13px;
}
.status.warn {
  color: var(--c-danger);
}
.status.ok {
  color: var(--c-header);
  font-weight: bold;
}
</style>
