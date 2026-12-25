<script setup>
defineProps({
  members: { type: Array, required: true },
  canChangeRole: { type: Boolean, default: false },
  canRemove: { type: Boolean, default: false },
  busy: { type: Boolean, default: false }
})

const emit = defineEmits(['remove', 'change-role'])

const roles = [
  { value: 'teamlead', label: 'Тимлид' },
  { value: 'student', label: 'Студент' }
]

function fullName(user) {
  return [
    user.last_name,
    user.first_name,
    user.middle_name
  ].filter(Boolean).join(' ')
}

function roleName(role) {
  return roles.find(r => r.value === role)?.label || role
}

function changeRole(user, event) {
  const role = event.target.value
  event.target.value = user.role
  emit('change-role', user.user_id, role)
}
</script>

<template>
  <table class="participants-table">
    <thead>
      <tr>
        <th>Участник</th>
        <th>Роль</th>
        <th v-if="canRemove"></th>
      </tr>
    </thead>

    <tbody>
      <tr v-for="user in members" :key="user.user_id">
        <td>{{ fullName(user) }}</td>

        <td>
          <select
            v-if="canChangeRole"
            :value="user.role"
            :disabled="busy"
            class="role-select"
            @change="changeRole(user, $event)"
          >
            <option
              v-for="r in roles"
              :key="r.value"
              :value="r.value"
            >
              {{ r.label }}
            </option>
          </select>

          <span v-else>
            {{ roleName(user.role) }}
          </span>
        </td>

        <td v-if="canRemove" class="action-cell">
          <button
            type="button"
            class="btn-delete"
            title="Удалить участника"
            :disabled="busy"
            @click="emit('remove', user.user_id)"
          >
            ✕
          </button>
        </td>
      </tr>

      <tr v-if="!members.length">
        <td
          :colspan="canRemove ? 3 : 2"
          class="empty"
        >
          В команде пока нет участников.
        </td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.participants-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.participants-table th {
  padding: 10px;
  border-bottom: 2px solid #ddd;
  color: #536B43;
  font-size: 14px;
  font-weight: bold;
}

.participants-table td {
  padding: 12px 10px;
  border-bottom: 1px solid #eee;
  color: #333;
  font-size: 14px;
}

.role-select {
  width: 100%;
  max-width: 150px;
  padding: 8px;
  background: #fff;
  color: #333;
  border: 1px solid #ccc;
  border-radius: 4px;
}

.role-select:focus {
  outline: none;
  border-color: #6FBF3E;
}

.action-cell {
  text-align: right;
  width: 50px;
}

.btn-delete {
  background: transparent;
  color: #e74c3c;
  border: none;
  cursor: pointer;
  font-size: 16px;
  font-weight: bold;
}

.btn-delete:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.empty {
  text-align: center;
  color: #999 !important;
  padding: 20px !important;
}
</style>