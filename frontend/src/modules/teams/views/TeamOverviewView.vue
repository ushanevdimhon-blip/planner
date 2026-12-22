<script setup>
import { inject, computed, ref, watch } from 'vue'
import { http } from '@/core/http'
import { getProject } from '@/modules/projects/api'
import { useAuthStore } from '@/modules/auth/stores/auth.store'

const team = inject('currentTeam')
const auth = useAuthStore()

const projectRole = ref('')
const error = ref('')
const saving = ref(false)

watch(() => team.value?.project_id, async (id, _, onCleanup) => {
  let active = true
  onCleanup(() => { active = false })

  projectRole.value = ''

  if (!id) return

  try {
    const project = await getProject(id)
    if (active) projectRole.value = project.my_role
  } catch {
    // Без подтверждённых прав редактирование недоступно.
  }
}, { immediate: true })

const canChangeRole = computed(() =>
  auth.isOrganizer || projectRole.value === 'curator'
)

const roleNames = {
  curator: 'Куратор проекта',
  teamlead: 'Тимлид',
  student: 'Студент',
  organizer: 'Организатор'
}

async function changeRole(member, event) {
  const role = event.target.value
  event.target.value = member.role

  if (!canChangeRole.value || saving.value) return

  saving.value = true
  error.value = ''

  try {
    const id = team.value.id

    await http.patch(
      `/teams/${id}/members/${member.user_id}/role`,
      { role }
    )

    const updated = await http.get(`/teams/${id}`)

    if (team.value?.id === id) {
      team.value = updated
    }
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="overview-tab">
    <h3 class="table-title">Состав команды</h3>

    <p v-if="error" class="ui-error">{{ error }}</p>

    <table v-if="team.members.length" class="members-table">
      <thead>
        <tr>
          <th>Участник</th>
          <th>Роль</th>
        </tr>
      </thead>

      <tbody>
        <tr
          v-for="member in team.members"
          :key="member.user_id"
        >
          <td>
            {{ member.last_name }}
            {{ member.first_name }}
            {{ member.middle_name }}
          </td>

          <td>
            <select
              v-if="canChangeRole && ['student', 'teamlead'].includes(member.role)"
              class="role-select"
              :value="member.role"
              :disabled="saving"
              @change="changeRole(member, $event)"
            >
              <option value="student">Студент</option>
              <option value="teamlead">Тимлид</option>
            </select>

            <span v-else>
              {{ roleNames[member.role] || member.role }}
            </span>
          </td>
        </tr>
      </tbody>
    </table>

    <p v-else class="footer-hint">
      В команде пока нет участников.
    </p>

    <p class="footer-hint">
      Выберите вкладку, чтобы открыть бэклог,
      канбан-доску или протоколы
    </p>
  </div>
</template>

<style scoped>
.overview-tab {
  padding: 10px 0;
}

.table-title {
  font-size: 14px;
  color: #536B43;
  font-weight: bold;
  margin: 0 0 15px 0;
}

.members-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 20px;
  border: 1px solid #ccc;
}

.members-table th,
.members-table td {
  border: 1px solid #ccc;
  padding: 10px 15px;
  text-align: left;
  color: #333;
  font-size: 14px;
}

.members-table th {
  background-color: #eee;
  font-weight: bold;
}

.role-cell {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.role-select {
  width: 100%;
  background: transparent;
  border: none;
  font-size: 14px;
  color: #333;
  outline: none;
  cursor: pointer;
}

.footer-hint {
  font-size: 13px;
  color: #888;
  margin-top: 15px;
}
</style>