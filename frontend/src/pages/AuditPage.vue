<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api.js'
import ActivityTable from '../components/ActivityTable.vue'
import { errorText, t } from '../i18n.js'

const rows = ref(null)
const error = ref('')
onMounted(async () => {
  try { rows.value = await api('GET', '/audit') } catch (e) { error.value = e.code }
})
</script>

<template>
  <h1>{{ t('audit') }}</h1>
  <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
  <p v-else-if="!rows">{{ t('loading') }}</p>
  <div v-else class="card wide-table"><ActivityTable :rows="rows" with-month /></div>
</template>
