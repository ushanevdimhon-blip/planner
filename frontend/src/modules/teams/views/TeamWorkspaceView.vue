<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const teamId = route.params.id 
const teamName = ref('Команда 1')
</script>

<template>
  <div class="workspace-wrapper">
    <div class="workspace-container">
      
      <router-link to="/projects" class="back-btn">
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
.workspace-wrapper { padding: 40px 20px; background-color: #F5EBDD; min-height: calc(100vh - 50px); }
.workspace-container { max-width: 900px; margin: 0 auto; padding: 30px; background-color: #fff; border: 1px solid #ddd; border-radius: 8px; }
.back-btn { display: inline-block; padding: 8px 16px; border: 1px solid #ccc; color: #555; text-decoration: none; font-size: 14px; border-radius: 4px; margin-bottom: 20px; }
.back-btn:hover { background-color: #f0f0f0; }
.page-title { color: #333; font-size: 20px; margin: 0 0 20px 0; font-weight: bold; }

.tabs-nav { display: flex; margin-bottom: 25px; }
.tab-link { padding: 10px 25px; background-color: #fff; color: #666; text-decoration: none; font-size: 14px; border: 1px solid #ccc; border-right: none; }
.tab-link:first-child { border-top-left-radius: 4px; border-bottom-left-radius: 4px; }
.tab-link:last-child { border-right: 1px solid #ccc; border-top-right-radius: 4px; border-bottom-right-radius: 4px; }
.tab-link:hover { background-color: #f9f9f9; }
.tab-link.active { background-color: #536B43; color: #fff; border-color: #536B43; }
.tab-content { color: #333; padding-top: 10px; }
</style>