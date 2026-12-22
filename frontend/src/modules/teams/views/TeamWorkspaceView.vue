<script setup>
import { onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const teamId = route.params.id

// Общая обёртка .page ограничивает ширину: на время работы в команде снимаем ограничение
onMounted(() => document.querySelector('main.page')?.classList.add('page--wide'))
onBeforeUnmount(() => document.querySelector('main.page')?.classList.remove('page--wide'))
</script>

<template>
  <div class="workspace-wrapper">
    <div class="workspace-container">
      <router-link to="/projects" class="back-btn">← К странице проекта</router-link>

      <h1 class="page-title">Рабочая область: Команда {{ teamId }}</h1>

      <nav class="tabs-nav">
        <router-link :to="`/teams/${teamId}/overview`" class="tab-link" active-class="active">Обзор</router-link>
        <router-link :to="`/teams/${teamId}/backlog`" class="tab-link" active-class="active">Бэклог</router-link>
        <router-link :to="`/teams/${teamId}/kanban`" class="tab-link" active-class="active">Канбан</router-link>
        <router-link :to="`/teams/${teamId}/protocols`" class="tab-link" active-class="active">Протоколы</router-link>
      </nav>

      <div class="tab-content">
        <router-view></router-view>
      </div>
    </div>
  </div>
</template>

<style scoped>
.workspace-wrapper { padding: 20px 24px; background-color: #F5EBDD; min-height: calc(100vh - 50px); }
.workspace-container { width: 100%; padding: 24px 30px; box-sizing: border-box; background-color: #fff; border: 1px solid #ddd; border-radius: 8px; }
.back-btn { display: inline-block; padding: 8px 16px; border: 1px solid #ccc; color: #555; text-decoration: none; font-size: 14px; border-radius: 4px; margin-bottom: 20px; }
.page-title { color: #333; font-size: 20px; margin: 0 0 20px 0; font-weight: bold; }
.tabs-nav { display: flex; margin-bottom: 25px; }
.tab-link { padding: 10px 25px; background-color: #fff; color: #666; text-decoration: none; font-size: 14px; border: 1px solid #ccc; border-right: none; }
.tab-link:first-child { border-top-left-radius: 4px; border-bottom-left-radius: 4px; }
.tab-link:last-child { border-right: 1px solid #ccc; border-top-right-radius: 4px; border-bottom-right-radius: 4px; }
.tab-link.active { background-color: #536B43; color: #fff; border-color: #536B43; }
.tab-content { color: #333; padding-top: 10px; }
</style>

<!-- Не scoped: стили для общей обёртки .page из AppLayout -->
<style>
.page.page--wide { max-width: none; margin: 0; padding: 0; }
</style>
