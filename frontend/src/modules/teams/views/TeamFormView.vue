<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TeamMembersTable from '../components/TeamMembersTable.vue'

const route = useRoute()
const router = useRouter()

// Если в URL есть id (например, /teams/1/edit), значит это редактирование
const isEdit = !!route.params.id 

// Фейковый флаг: является ли текущий пользователь Куратором (для проверки ролей)
const isCurrentUserCurator = ref(true) 

const form = reactive({
  name: 'Команда 1',
  limit: 5,
  members: [
    { id: 1, name: 'Смирнова Е.', role: 'curator' },
    { id: 2, name: 'Иванов А.', role: 'member' },
    { id: 3, name: 'Петрова М.', role: 'member' }
  ]
})

// Состояние для диалогового окна приглашения
const isInviteModalOpen = ref(false)
const inviteLink = ref('https://planner.example/invite/a1b2c3d4')

// Добавление участника (с проверкой лимита)
const addParticipant = () => {
  if (form.members.length >= form.limit) {
    alert('Достигнут лимит участников! Увеличьте лимит или удалите кого-то.')
    return
  }
  form.members.push({ id: Date.now(), name: 'Новый участник', role: 'member' })
}

const removeParticipant = (index) => {
  form.members.splice(index, 1)
}

const changeRole = (index, newRole) => {
  form.members[index].role = newRole
}

const copyLink = async () => {
  try {
    await navigator.clipboard.writeText(inviteLink.value)
    alert('Ссылка скопирована!')
  } catch (e) {
    alert('Ошибка копирования')
  }
}

const saveTeam = () => {
  console.log('Сохраняем на бэкенд:', form)
  // После сохранения возвращаемся назад
  router.back() 
}
</script>

<template>
  <div class="form-wrapper">
    <div class="form-container">
      <!-- Заголовок меняется от маршрута -->
      <h1 class="title">{{ isEdit ? 'Редактирование команды' : 'Создание команды' }}</h1>

      <div class="main-fields">
        <label class="field">
          <span>Название команды</span>
          <input v-model="form.name" type="text" placeholder="Введите название" />
        </label>
        <label class="field">
          <span>Лимит участников</span>
          <input v-model.number="form.limit" type="number" min="1" />
        </label>
      </div>

      <!-- Таблица участников -->
      <div class="participants-section">
        <div class="section-header">
          <h2>Участники ({{ form.members.length }} / {{ form.limit }})</h2>
          
          <button 
            type="button" 
            class="btn-add" 
            @click="addParticipant"
            :disabled="form.members.length >= form.limit"
          >
            + Добавить участника
          </button>
        </div>

        <TeamMembersTable 
          :members="form.members" 
          :is-curator="isCurrentUserCurator"
          @remove="removeParticipant"
          @change-role="changeRole"
        />
      </div>

      <div class="invite-link-section">
        <button type="button" class="btn-invite" @click="isInviteModalOpen = true">
          🔗 Ссылка-приглашение
        </button>
      </div>

      <div class="actions">
        <button type="button" class="btn-secondary" @click="router.back()">Отмена</button>
        <button type="button" class="btn-primary" @click="saveTeam">Сохранить команду</button>
      </div>
    </div>

    <!-- МОДАЛЬНОЕ ОКНО ДЛЯ ССЫЛКИ -->
    <div v-if="isInviteModalOpen" class="modal-overlay" @click.self="isInviteModalOpen = false">
      <div class="modal-content">
        <h3>Ссылка-приглашение</h3>
        <p class="modal-subtitle">Отправьте эту ссылку, чтобы пригласить человека в команду</p>
        
        <div class="modal-input-group">
          <input type="text" :value="inviteLink" readonly />
          <button @click="copyLink" class="btn-copy">Скопировать</button>
        </div>

        <button class="btn-close" @click="isInviteModalOpen = false">Закрыть</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.form-wrapper { padding: 40px 20px; background-color: #F5EBDD; min-height: calc(100vh - 41px); }
.form-container { max-width: 900px; margin: 0 auto; padding: 30px; background-color: #ffffff; border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
.title { margin: 0 0 20px 0; font-size: 22px; color: #536B43; font-weight: bold; }

.main-fields { display: flex; gap: 20px; margin-bottom: 25px; }
.field { display: flex; flex-direction: column; gap: 5px; font-size: 14px; color: #333; flex: 1; font-weight: 500; }
input { padding: 10px; font-size: 14px; color: #333; background: #fff; border: 1px solid #ccc; border-radius: 4px; box-sizing: border-box; }
input:focus { outline: none; border-color: #6FBF3E; }

.participants-section { border: 1px solid #eee; padding: 20px; margin-bottom: 20px; border-radius: 6px; }
.section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
.section-header h2 { font-size: 16px; color: #536B43; margin: 0; }

.btn-add { padding: 8px 14px; font-size: 13px; background: #6FBF3E; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; transition: background 0.2s; }
.btn-add:hover:not(:disabled) { background: #5aa62c; }
.btn-add:disabled { background: #ccc; cursor: not-allowed; }

.invite-link-section { margin-bottom: 25px; }
.btn-invite { padding: 12px 20px; font-size: 14px; background: transparent; color: #536B43; border: 2px dashed #536B43; border-radius: 6px; cursor: pointer; width: 100%; font-weight: bold; transition: background 0.2s; }
.btn-invite:hover { background: rgba(83, 107, 67, 0.1); }

.actions { display: flex; justify-content: flex-end; gap: 15px; margin-top: 20px; }
.btn-primary { padding: 12px 24px; font-size: 15px; font-weight: bold; border-radius: 6px; cursor: pointer; background: #6FBF3E; color: #fff; border: none; transition: background 0.2s; }
.btn-primary:hover { background: #5aa62c; }
.btn-secondary { padding: 12px 24px; font-size: 15px; font-weight: bold; border-radius: 6px; cursor: pointer; background: transparent; color: #666; border: 1px solid #ccc; }
.btn-secondary:hover { background: #f5f5f5; }

.modal-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.4); display: flex; justify-content: center; align-items: center; z-index: 1000; }
.modal-content { background: #F5EBDD; padding: 30px; border: 1px solid #536B43; border-radius: 8px; width: 100%; max-width: 500px; box-shadow: 0 10px 25px rgba(0,0,0,0.2); }
.modal-content h3 { margin: 0 0 10px 0; color: #536B43; font-size: 20px; }
.modal-subtitle { color: #555; font-size: 14px; margin-bottom: 20px; }
.modal-input-group { display: flex; gap: 10px; margin-bottom: 20px; }
.modal-input-group input { flex: 1; border: 1px solid #536B43; }
.btn-copy { padding: 0 15px; background: #6FBF3E; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-weight: bold; }
.btn-close { width: 100%; padding: 10px; background: transparent; color: #536B43; border: 1px solid #536B43; border-radius: 4px; cursor: pointer; font-weight: bold; }
.btn-close:hover { background: #e8dfd0; }
</style>