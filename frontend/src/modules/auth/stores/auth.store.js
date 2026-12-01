import { ref, computed } from 'vue'
import { defineStore } from 'pinia'

// Хранит токен авторизации. Ключ в localStorage тот же, что читает core/http.js.
const KEY = 'access_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(KEY) || '')
  const isLoggedIn = computed(() => !!token.value)

  function setToken(value) {
    token.value = value
    localStorage.setItem(KEY, value)
  }

  function logout() {
    token.value = ''
    localStorage.removeItem(KEY)
  }

  return { token, isLoggedIn, setToken, logout }
})
