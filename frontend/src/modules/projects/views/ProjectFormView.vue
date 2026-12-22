<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/modules/auth/stores/auth.store'
import { getProject, createProject, updateProject } from '@/modules/projects/api'
import { getCurators } from '@/modules/users/api'
import { ensureUser, roleInProject } from '@/core/roles'

// Одна форма для двух маршрутов: /projects/new и /projects/:id/edit
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const id = route.params.id
const isEdit = !!id

const form = reactive({
  name: '',
  goal: '',
  description: '',
  start_date: '',
  end_date: '',
  curator_id: null,
})

const errors = reactive({
  name: false,
  goal: false,
  start_date: false,
  end_date: false,
})

const curators = ref([])
const loading = ref(true)
const sending = ref(false)
const error = ref('')
const denied = ref(false)
const curatorsError = ref('')

// Создавать и редактировать может только Организатор
const noAccess = computed(() => denied.value || (!isEdit && auth.user && !auth.isOrganizer))

onMounted(async () => {
  try {
    // Список кураторов не должен ломать форму: если он недоступен, проект всё равно можно сохранить
    try {
      curators.value = await getCurators()
    } catch {
      curatorsError.value = 'Список кураторов недоступен: куратора можно назначить позже.'
    }
    if (isEdit) {
      const [p, user] = await Promise.all([getProject(id), ensureUser()])
      if (roleInProject(p, user) !== 'organizer') {
        denied.value = true
        return
      }
      Object.assign(form, {
        name: p.name,
        goal: p.goal || '',
        description: p.description || '',
        start_date: p.start_date,
        end_date: p.end_date,
        curator_id: p.curator?.id ?? p.curator_id ?? null,
      })
    }
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function submit() {
  error.value = ''

  // Обязательные поля подсвечиваем
  errors.name = !form.name.trim()
  errors.goal = !form.goal.trim()
  errors.start_date = !form.start_date
  errors.end_date = !form.end_date
  if (errors.name || errors.goal || errors.start_date || errors.end_date) {
    error.value = 'Заполните выделенные поля'
    return
  }

  // Дата окончания не раньше даты начала (даты в формате ГГГГ-ММ-ДД сравниваются как строки)
  if (form.end_date < form.start_date) {
    errors.end_date = true
    error.value = 'Дата окончания не может быть раньше даты начала'
    return
  }

  sending.value = true
  try {
    const payload = {
      name: form.name.trim(),
      goal: form.goal.trim(),
      description: form.description.trim(),
      start_date: form.start_date,
      end_date: form.end_date,
      curator_id: form.curator_id,
    }
    const saved = isEdit ? await updateProject(id, payload) : await createProject(payload)
    // После сохранения открываем страницу проекта
    router.push(`/projects/${saved?.id ?? id}`)
  } catch (e) {
    error.value =
      e.status === 403
        ? `Недостаточно прав: проекты создаёт и редактирует только Организатор. Сейчас вы вошли как: ${auth.user?.role_name ?? 'неизвестная роль'}.`
        : e.message
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <div class="page-head">
    <h1>{{ isEdit ? 'Редактирование проекта' : 'Новый проект' }}</h1>
  </div>

  <p v-if="loading" class="ui-muted">Загрузка...</p>

  <template v-else-if="noAccess">
    <p class="ui-error">Создавать и редактировать проекты может только Организатор.</p>
    <RouterLink to="/projects" class="ui-btn ui-btn--secondary">К списку проектов</RouterLink>
  </template>

  <form v-else class="ui-card form" novalidate @submit.prevent="submit">
    <label class="ui-field">
      <span>Название</span>
      <input v-model="form.name" type="text" class="ui-input"
        :class="{ invalid: errors.name }" @input="errors.name = false" />
    </label>

    <label class="ui-field">
      <span>Цель</span>
      <input v-model="form.goal" type="text" class="ui-input"
        :class="{ invalid: errors.goal }" @input="errors.goal = false" />
    </label>

    <label class="ui-field">
      <span>Описание</span>
      <textarea v-model="form.description" class="ui-input" rows="3"></textarea>
    </label>

    <div class="row">
      <label class="ui-field">
        <span>Дата начала</span>
        <input v-model="form.start_date" type="date" class="ui-input"
          :class="{ invalid: errors.start_date }" @input="errors.start_date = false" />
      </label>
      <label class="ui-field">
        <span>Дата окончания</span>
        <input v-model="form.end_date" type="date" class="ui-input"
          :class="{ invalid: errors.end_date }" @input="errors.end_date = false" />
      </label>
    </div>

    <label class="ui-field">
      <span>Куратор</span>
      <select v-model="form.curator_id" class="ui-input">
        <option :value="null">Не назначен</option>
        <option v-for="c in curators" :key="c.id" :value="c.id">{{ c.full_name }}</option>
      </select>
    </label>
    <p v-if="curatorsError" class="ui-muted note">{{ curatorsError }}</p>

    <p v-if="error" class="ui-error">{{ error }}</p>

    <div class="ui-actions">
      <button type="submit" class="ui-btn" :disabled="sending">
        {{ sending ? 'Сохраняем...' : 'Сохранить' }}
      </button>
      <RouterLink :to="isEdit ? `/projects/${id}` : '/projects'" class="ui-btn ui-btn--secondary">
        Отмена
      </RouterLink>
    </div>
  </form>
</template>

<style scoped>
.form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.row {
  display: flex;
  gap: 12px;
}
.note {
  margin: 0;
  font-size: 12px;
}
.row .ui-field {
  flex: 1;
  min-width: 0;
}
.ui-actions {
  margin-top: 4px;
}
</style>
