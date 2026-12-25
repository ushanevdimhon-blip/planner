import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

// Хранит токен авторизации и текущего пользователя.
// Ключ в localStorage тот же, что читает core/http.js.
const KEY = 'access_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(KEY) || '')
  const user = ref(null) // { id, full_name, system_role }, загружается из GET /users/me
  const isLoggedIn = computed(() => !!token.value)
  const isOrganizer = computed(() => user.value?.role === 'organizer')

const isOrganizer = computed(() => (user.value?.role ?? user.value?.system_role) === 'organizer')
  function setToken(value) {
    token.value = value
    localStorage.setItem(KEY, value)
  }

  function setUser(value) {
    user.value = value
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem(KEY)
  }

  return { token, user, isLoggedIn, isOrganizer, setToken, setUser, logout }
})
