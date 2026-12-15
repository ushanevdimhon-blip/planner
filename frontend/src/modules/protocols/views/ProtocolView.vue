<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getMockUser } from '@/core/mockRole'
import { USE_MOCK } from '@/core/config'
import { getProtocol, updateProtocol, createTaskFromDecision } from '../api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const teamId = route.params.id
const protocolId = route.params.protocolId
const isNew = protocolId === 'new'

const isTeamlead = computed(() => {
  if (USE_MOCK) return getMockUser() === 'teamlead'
  return ['teamlead', 'Тимлид', 'team_lead'].includes(auth.user?.role)
})

const protocol = reactive({
  title: 'Приёмка этапа 1',
  date: '14.10.2026',
  participants: ['Смирнова Е.', 'Иванов А.', 'Петрова М.'],
  current_issues: '',
  conclusions: '',
  decisions: []
})

const loading = ref(true)
const saving = ref(false)
const message = ref('')
const error = ref('')

onMounted(async () => {
  try {
    const data = await getProtocol(protocolId)
    Object.assign(protocol, data)
  } catch (e) {
    error.value = e.message || 'Не удалось загрузить протокол'
  } finally {
    loading.value = false
  }
})

const addDecision = () => {
  protocol.decisions.push({
    id: Date.now(),
    text: '',
    taskCreated: false,
    taskTitle: ''
  })
}

const saveProtocol = async () => {
  error.value = ''
  message.value = ''
  saving.value = true
  try {
    await updateProtocol(protocolId, { ...protocol })
    message.value = 'Протокол сохранён'
  } catch (e) {
    error.value = e.message || 'Ошибка сохранения'
  } finally {
    saving.value = false
  }
}

const handleCreateTask = async (decision) => {
  if (!isTeamlead.value) return
  if (!decision.text.trim()) {
    error.value = 'Сначала заполните текст решения'
    return
  }

  try {
    const task = await createTaskFromDecision(protocolId, {
      title: decision.text,
      protocol_id: protocolId
    })
    decision.taskCreated = true
    decision.taskTitle = task.title || decision.text
    message.value = `Задача «${decision.taskTitle}» создана`
  } catch (e) {
    error.value = e.message || 'Не удалось создать задачу'
  }
}
</script>

<template>
  <div class="protocol-page">
    <div class="top-bar">
      <router-link :to="`/teams/${teamId}/protocols`" class="ui-btn ui-btn--secondary">
        ← Назад
      </router-link>

      <div class="top-actions">
        <button class="ui-btn" :disabled="saving" @click="saveProtocol">
          {{ saving ? 'Сохраняем...' : 'Сохранить' }}
        </button>

        <button
          v-if="isTeamlead"
          class="ui-btn ui-btn--secondary"
          @click="addDecision"
        >
          Создать задачу
        </button>
      </div>
    </div>

    <p v-if="loading" class="ui-muted">Загрузка...</p>

    <template v-else>
      <h2 class="protocol-title">
        Протокол: {{ protocol.title }} ({{ protocol.date }})
      </h2>

      <p v-if="protocol.participants?.length" class="participants">
        <strong>Участники:</strong> {{ protocol.participants.join(', ') }}
      </p>

      <label class="field">
        <span>Текущие вопросы</span>
        <textarea v-model="protocol.current_issues" rows="3" placeholder="Введите текущие вопросы"></textarea>
      </label>

      <label class="field">
        <span>Выводы</span>
        <textarea v-model="protocol.conclusions" rows="3" placeholder="Введите выводы"></textarea>
      </label>

      <div class="decisions-block">
        <h3>Фиксация решений и задачи из протокола</h3>

        <table class="decisions-table">
          <thead>
            <tr>
              <th>Решение</th>
              <th>Задача в бэклоге</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in protocol.decisions" :key="d.id">
              <td>
                <input v-model="d.text" type="text" placeholder="Текст решения" />
              </td>
              <td class="task-cell">
                <template v-if="d.taskCreated">
                  <span class="done">Задача создана ✓</span>
                  <span class="tag">из протокола</span>
                </template>
                <template v-else-if="isTeamlead">
                  <button class="btn-small" @click="handleCreateTask(d)">
                    Создать задачу
                  </button>
                </template>
                <span v-else class="ui-muted">—</span>
              </td>
            </tr>
            <tr v-if="!protocol.decisions.length">
              <td colspan="2" class="ui-muted" style="text-align: center; padding: 16px;">
                Решений пока нет. Нажмите «Создать задачу», чтобы добавить решение.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <p v-if="error" class="ui-error">{{ error }}</p>
      <p v-if="message" class="ok">{{ message }}</p>
    </template>
  </div>
</template>

<style scoped>
.protocol-page {
  padding: 10px 0;
}

.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  gap: 12px;
}

.top-actions {
  display: flex;
  gap: 10px;
}

.protocol-title {
  margin: 0 0 8px;
  font-size: 20px;
  color: #536B43;
}

.participants {
  margin: 0 0 18px;
  font-size: 14px;
  color: #555;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
  font-size: 14px;
  font-weight: 500;
  color: #333;
}

textarea,
input[type="text"] {
  width: 100%;
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 4px;
  font-family: inherit;
  font-size: 14px;
  box-sizing: border-box;
  background: #fff;
  color: #333;
}

textarea:focus,
input[type="text"]:focus {
  outline: none;
  border-color: #6FBF3E;
}

.decisions-block {
  margin-top: 10px;
}

.decisions-block h3 {
  margin: 0 0 10px;
  font-size: 15px;
  color: #536B43;
}

.decisions-table {
  width: 100%;
  border-collapse: collapse;
  border: 1px solid #ddd;
}

.decisions-table th,
.decisions-table td {
  border: 1px solid #ddd;
  padding: 10px;
  text-align: left;
  font-size: 14px;
}

.decisions-table th {
  background: #f5f5f5;
  color: #333;
  font-weight: bold;
}

.task-cell {
  width: 40%;
}

.done {
  color: #2e7d32;
  font-weight: bold;
  margin-right: 8px;
}

.tag {
  display: inline-block;
  padding: 2px 6px;
  font-size: 11px;
  background: #e8f5e0;
  color: #536B43;
  border-radius: 4px;
}

.btn-small {
  padding: 6px 12px;
  background: #6FBF3E;
  color: #fff;
  border: none;
  border-radius: 4px;
  font-weight: bold;
  cursor: pointer;
  font-size: 13px;
}

.btn-small:hover {
  background: #5aa62c;
}

.ok {
  color: #2e7d32;
  font-size: 14px;
  margin-top: 10px;
}
</style>