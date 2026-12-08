<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const teamId = route.params.id // В роутере теперь :id
const teamName = ref('Команда 1')
</script>

<template>
  <div class="workspace-wrapper">
    <div class="workspace-container">
      
      <router-link :to="`/projects/1`" class="back-btn">
        ← К странице проекта
      </router-link>

      <h1 class="page-title">Рабочая область: {{ teamName }}</h1>

      <!-- Вкладки -->
      <nav class="tabs-nav">
        <router-link :to="`/teams/${teamId}/overview`" class="tab-link" active-class="active">Обзор</router-link>
        <router-link :to="`/teams/${teamId}/backlog`" class="tab-link" active-class="active">Бэклог</router-link>
        <router-link :to="`/teams/${teamId}/kanban`" class="tab-link" active-class="active">Канбан</router-link>
        <router-link :to="`/teams/${teamId}/protocols`" class="tab-link" active-class="active">Протоколы</router-link>
      </nav>

      <!-- Сюда рендерится контент вкладки -->
      <div class="tab-content">
        <router-view></router-view>
      </div>

    </div>
  </div>
</template>

<style scoped>
/* Оставляем только стили рабочей области (без шапки) */
.workspace-wrapper {
  padding: 40px 20px;
  background-color: #1a1a1a; 
  min-height: calc(100vh - 41px);
}

.workspace-container {
  max-width: 900px;
  margin: 0 auto;
  padding: 25px;
  background-color: #121212; 
  border: 2px solid #888; 
}

.back-btn {
  display: inline-block;
  padding: 8px 16px;
  border: 1px solid #888;
  color: #ccc;
  text-decoration: none;
  font-size: 14px;
  border-radius: 4px;
  margin-bottom: 20px;
}
.back-btn:hover { background-color: #222; }

.page-title {
  color: #fff;
  font-size: 20px;
  margin: 0 0 20px 0;
}

.tabs-nav {
  display: flex;
  margin-bottom: 25px;
}

.tab-link {
  padding: 10px 25px;
  background-color: #121212;
  color: #ccc;
  text-decoration: none;
  font-size: 14px;
  border: 1px solid #444;
  border-right: none; 
}

.tab-link:first-child {
  border-top-left-radius: 4px;
  border-bottom-left-radius: 4px;
}

.tab-link:last-child {
  border-right: 1px solid #444;
  border-top-right-radius: 4px;
  border-bottom-right-radius: 4px;
}

.tab-link:hover { background-color: #222; }

.tab-link.active {
  background-color: #2a3a5a;
  color: #fff;
  border-color: #444;
}

.tab-content {
  color: #eee;
  padding-top: 10px;
}
</style>