<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <div class="page-head">
    <h1>Рабочая область команды №{{ route.params.id }}</h1>
  </div>
  <div class="ui-empty">Здесь будут бэклог, спринты и канбан-доска. Раздел в разработке.</div>
</template>
