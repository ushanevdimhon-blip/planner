<script setup>
import { ref } from 'vue'

// В реальности эти данные придут с бэкенда
const inviteLink = ref('https://planner.example/invite/a1b2c3d4')
const teamName = ref('Команда 1')
const daysLeft = ref(7)
const spotsLeft = ref(5)
const maxSpots = ref(5)

const copied = ref(false)

//копирование ссылки
const copyLink = async () => {
  try {
    await navigator.clipboard.writeText(inviteLink.value)
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch (err) {
    alert('Не удалось скопировать ссылку')
  }
}

//перевыпуск ссылки
const regenerateLink = async () => {
  const newToken = Math.random().toString(36).substring(2, 10)
  inviteLink.value = `https://planner.example/invite/${newToken}`
  copied.value = false
  alert('Ссылка успешно перевыпущена! Старая больше не работает.')
}
</script>

<template>
  <header class="card-header">
    <div class="logo">Планировщик ПП</div>
    <nav class="nav-links">
      <router-link to="/" class="nav-item">Главная</router-link>
      <router-link to="/schedule" class="nav-item">Расписание</router-link>
      <router-link to="/notifications" class="nav-item">Уведомления</router-link>
      <router-link to="/profile" class="nav-item">Профиль</router-link>
    </nav>
  </header>

  <div class="page-wrapper">
    <div class="card">
      <div class="card-body">
        
        <h1 class="title">Ссылка-приглашение в команду</h1>
        <p class="subtitle">{{ teamName }} — одна ссылка на всю команду</p>

        <div class="field">
          <span>Ссылка</span>
          <input 
            type="text" 
            :value="inviteLink" 
            readonly 
            class="link-input"
          />
        </div>

        <p class="meta-info">
          Действует {{ daysLeft }} дней · Осталось мест: {{ spotsLeft }} из {{ maxSpots }}
        </p>

        <div class="actions">
          <button class="btn btn-primary" @click="copyLink">
            {{ copied ? 'Скопировано!' : 'Скопировать ссылку' }}
          </button>
          <button class="btn btn-secondary" @click="regenerateLink">
            Перевыпустить ссылку
          </button>
        </div>

        <p class="hint">
          При перевыпуске старая ссылка перестаёт работать
        </p>

      </div>
    </div>
  </div>
</template>

<style scoped>

.card-header {
  width: 100%;
  padding: 10px 20px;
  background-color: #5b7fbf;
  color: #000;
  font-size: 16px;
  font-weight: bold;
  box-sizing: border-box;
  display: flex;
  align-items: center;
}

.logo { margin-right: 40px; }

.nav-links { display: flex; gap: 30px; }

.nav-item {
  color: #000;
  text-decoration: none;
  font-size: 15px;
  transition: color 0.2s;
}

.nav-item:hover,
.nav-item.router-link-active {
  color: #fff;
}

.page-wrapper {
  padding-top: 70px;
  padding-bottom: 130px;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: calc(100vh - 41px);
  box-sizing: border-box;
}

.card {
  width: 100%;
  max-width: 700px;
  border: 1px solid #888;
  background: #121212;
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 30px 40px;
}

.title { margin: 0 0 2px; font-size: 20px; color: #ffffff; }
.subtitle, .meta-info, .hint { margin: 0; font-size: 13px; color: #888; }

.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
  color: #eee;
  margin-top: 10px;
}

input {
  width: 100%;
  padding: 8px 10px;
  font-size: 14px;
  color: #eee;
  background: #121212;
  border: 1px solid #888;
  box-sizing: border-box;
}

.actions { display: flex; gap: 12px; margin-top: 10px; }

button {
  flex: 1;
  padding: 10px;
  font-size: 15px;
  font-weight: bold;
  color: #ccc;
  background: #1f2937;
  border: 1px solid #5b7fbf;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}

.btn-secondary { border: 1px solid #888; }
button:hover { background: #2a3749; }
</style>