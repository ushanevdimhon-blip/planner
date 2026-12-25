<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  links: {
    type: String,
    default: ''
  },
  canEdit: Boolean,
  disabled: Boolean,
  modelValue: {
    type: String,
    default: ''
  }
})

const emit = defineEmits([
  'update:modelValue',
  'add'
])

const error = ref('')

const items = computed(() =>
  (props.links || '')
    .split('\n')
    .map(link => link.trim())
    .filter(Boolean)
)

function isValidUrl(value) {
  try {
    const url = new URL(value)

    return ['http:', 'https:'].includes(url.protocol)
  } catch {
    return false
  }
}

function addLink() {
  error.value = ''

  const value = props.modelValue.trim()

  if (!isValidUrl(value)) {
    error.value = 'Введите корректную ссылку HTTP или HTTPS'
    return
  }

  if (items.value.includes(value)) {
    error.value = 'Такая ссылка уже добавлена'
    return
  }

  emit('add', value)
}
</script>

<template>
  <section class="links-section">

    <h3>Ссылки на материалы</h3>

    <p v-if="!items.length" class="empty">
      Материалы пока не добавлены.
    </p>

    <ul v-else>
      <li v-for="(link, index) in items" :key="index">
        <a
          v-if="isValidUrl(link)"
          :href="link"
          target="_blank"
          rel="noopener noreferrer"
        >
          {{ link }}
        </a>
        <span v-else>{{ link }}</span>
      </li>
    </ul>

    <form
      v-if="canEdit"
      class="link-form"
      @submit.prevent="addLink"
    >
      <input
        :value="modelValue"
        type="url"
        placeholder="https://"
        :disabled="disabled"
        @input="emit('update:modelValue', $event.target.value); error = ''"
      />

      <button
        type="submit"
        class="ui-btn"
        :disabled="disabled"
      >
        Добавить
      </button>
    </form>

    <p v-if="error" class="ui-error">{{ error }}</p>

  </section>
</template>

<style scoped>
.links-section {
  padding: 18px;
  border: 1px solid #ddd;
  border-radius: 6px;
  margin-top: 20px;
}

h3 {
  color: #536B43;
  font-size: 16px;
  margin: 0 0 12px;
}

ul {
  padding-left: 20px;
  overflow-wrap: anywhere;
}

a {
  color: #536B43;
}

.empty {
  color: #888;
  font-size: 14px;
}

.link-form {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

input {
  flex: 1;
  min-width: 0;
  padding: 10px;
  border: 1px solid #ccc;
  border-radius: 5px;
}
</style>