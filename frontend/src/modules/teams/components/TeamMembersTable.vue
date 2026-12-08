<script setup>
const props = defineProps({
  members: { type: Array, required: true },
  isCurator: { type: Boolean, default: false }
})

const emit = defineEmits(['remove', 'change-role'])

const roles = [
  { value: 'curator', label: 'Куратор' },
  { value: 'member', label: 'Участник' }
]
</script>

<template>
  <table class="participants-table">
    <thead>
      <tr>
        <th>Участник</th>
        <th>Роль</th>
        <th v-if="isCurator"></th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="(user, index) in members" :key="user.id">
        <td>{{ user.name }}</td>
        <td>
          <select 
            v-if="isCurator" 
            :value="user.role" 
            @change="emit('change-role', index, $event.target.value)"
            class="role-select"
          >
            <option v-for="r in roles" :key="r.value" :value="r.value">
              {{ r.label }}
            </option>
          </select>
          <span v-else>
            {{ user.role === 'curator' ? 'Куратор' : 'Участник' }}
          </span>
        </td>
        <td v-if="isCurator" class="action-cell">
          <button type="button" class="btn-delete" @click="emit('remove', index)" title="Удалить">
            ✕
          </button>
        </td>
      </tr>
      <tr v-if="members.length === 0">
        <td colspan="3" style="text-align: center; color: #999; padding: 20px;">Нет участников</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.participants-table { width: 100%; border-collapse: collapse; text-align: left; }
.participants-table th { padding: 10px; border-bottom: 2px solid #ddd; color: #536B43; font-size: 14px; font-weight: bold; }
.participants-table td { padding: 12px 10px; border-bottom: 1px solid #eee; color: #333; font-size: 14px; }

.role-select { 
  width: 100%; 
  max-width: 150px; 
  padding: 8px; 
  background: #fff; 
  color: #333; 
  border: 1px solid #ccc; 
  border-radius: 4px; 
  outline: none;
}
.role-select:focus { border-color: #6FBF3E; }

.action-cell { text-align: right; width: 50px; }
.btn-delete { background: transparent; color: #e74c3c; border: none; cursor: pointer; font-size: 16px; font-weight: bold; transition: opacity 0.2s; }
.btn-delete:hover { opacity: 0.7; }
</style>