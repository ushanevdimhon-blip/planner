<script setup>
import { reactive, ref } from 'vue'
import { http } from '@/core/http'

const emit = defineEmits(['close', 'success'])

const form = reactive({
  current_password: '',
  new_password: '',
  confirm_password: ''
})

const errors = reactive({
  current_password: '',
  new_password: '',
  confirm_password: '',
  common: ''
})

const sending = ref(false)

function validate() {
  errors.current_password = ''
  errors.new_password = ''
  errors.confirm_password = ''
  errors.common = ''

  if (!form.current_password) {
    errors.current_password = 'Введите текущий пароль'
  } else if (form.current_password.length > 128) {
    errors.current_password = 'Пароль слишком длинный'
  }

  if (!form.new_password) {
    errors.new_password = 'Введите новый пароль'
  } else if (form.new_password.length < 8) {
    errors.new_password =
      'Пароль должен содержать минимум 8 символов'
  } else if (form.new_password.length > 128) {
    errors.new_password =
      'Пароль должен содержать не более 128 символов'
  } else if (
    form.new_password === form.current_password
  ) {
    errors.new_password =
      'Новый пароль должен отличаться от текущего'
  }

  if (!form.confirm_password) {
    errors.confirm_password =
      'Повторите новый пароль'
  } else if (
    form.confirm_password !== form.new_password
  ) {
    errors.confirm_password =
      'Пароли не совпадают'
  }

  return (
    !errors.current_password &&
    !errors.new_password &&
    !errors.confirm_password
  )
}

async function handleSubmit() {
  if (sending.value || !validate()) return

  sending.value = true

  try {
    await http.post('/auth/change-password', {
      current_password: form.current_password,
      new_password: form.new_password
    })

    form.current_password = ''
    form.new_password = ''
    form.confirm_password = ''

    emit('success')

  } catch (e) {

    if (
      e.status === 401 &&
      e.data?.detail === 'Invalid credentials'
    ) {
      errors.current_password =
        'Неверный текущий пароль'

    } else if (
      e.status === 409 &&
      e.data?.detail === 'new password must differ from current'
    ) {
      errors.new_password =
        'Новый пароль должен отличаться от текущего'

    } else {
      errors.common =
        e.message || 'Не удалось сменить пароль'
    }

  } finally {
    sending.value = false
  }
}

function closeDialog() {
  if (!sending.value) {
    emit('close')
  }
}
</script>

<template>
  <div class="modal-overlay" @click.self="closeDialog">
    <div class="modal-card">

      <h3>Смена пароля</h3>

      <label class="field">
        <span>Текущий пароль</span>
        <input
          v-model="form.current_password"
          type="password"
          autocomplete="current-password"
          placeholder="••••••••"
          :class="{ invalid: errors.current_password }"
        />
        <small v-if="errors.current_password" class="error">
          {{ errors.current_password }}
        </small>
      </label>

      <label class="field">
        <span>Новый пароль</span>
        <input
          v-model="form.new_password"
          type="password"
          autocomplete="new-password"
          placeholder="Минимум 8 символов"
          :class="{ invalid: errors.new_password }"
        />
        <small v-if="errors.new_password" class="error">
          {{ errors.new_password }}
        </small>
      </label>

      <label class="field">
        <span>Повторите новый пароль</span>
        <input
          v-model="form.confirm_password"
          type="password"
          autocomplete="new-password"
          placeholder="••••••••"
          :class="{ invalid: errors.confirm_password }"
        />
        <small v-if="errors.confirm_password" class="error">
          {{ errors.confirm_password }}
        </small>
      </label>

      <p v-if="errors.common" class="error">
        {{ errors.common }}
      </p>

      <div class="modal-actions">

        <button
          type="button"
          class="btn-secondary"
          :disabled="sending"
          @click="closeDialog"
        >
          Отмена
        </button>

        <button
          type="button"
          class="btn-primary"
          :disabled="sending"
          @click="handleSubmit"
        >
          {{ sending ? 'Сохраняем...' : 'Сменить пароль' }}
        </button>

      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.modal-card {
  width: 100%;
  max-width: 460px;
  background: #F5EBDD;
  border: 1px solid #536B43;
  border-radius: 8px;
  padding: 28px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

h3 {
  margin: 0;
  color: #536B43;
  font-size: 20px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 5px;
  font-size: 14px;
  color: #333;
  font-weight: 500;
}

input {
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: #fff;
  font-size: 14px;
}

input.invalid {
  border-color: #e74c3c;
}

.error {
  color: #e74c3c;
  font-size: 12px;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 8px;
}

.btn-primary {
  padding: 10px 18px;
  background: #6FBF3E;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
}

.btn-secondary {
  padding: 10px 18px;
  background: transparent;
  color: #536B43;
  border: 1px solid #536B43;
  border-radius: 6px;
  font-weight: bold;
  cursor: pointer;
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>