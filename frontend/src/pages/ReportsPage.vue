<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api.js'
import StatusBadge from '../components/StatusBadge.vue'
import { month, time } from '../format.js'
import { errorText, t } from '../i18n.js'
import { session } from '../session.js'

const reports = ref(null)
const error = ref('')
onMounted(async () => {
  try { reports.value = await api('GET', '/reports') } catch (e) { error.value = e.code }
})
</script>

<template>
  <div class="page-head">
    <h1>{{ t('reports') }}</h1>
    <RouterLink v-if="session.user?.role === 'maker'" class="button primary" to="/reports/new">{{ t('uploadMonth') }}</RouterLink>
  </div>
  <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
  <p v-else-if="!reports">{{ t('loading') }}</p>
  <p v-else-if="!reports.length">{{ t('noMonths') }}</p>
  <div v-else class="card wide-table">
    <table>
      <thead><tr><th>{{ t('month') }}</th><th>{{ t('status') }}</th><th class="num">{{ t('issues') }}</th><th>{{ t('updated') }}</th></tr></thead>
      <tbody>
        <tr v-for="r in reports" :key="r.id">
          <td><RouterLink :to="`/reports/${r.id}`">{{ month(r.period) }}</RouterLink></td>
          <td><StatusBadge :status="r.status" /></td><td class="num">{{ r.issues }}</td><td>{{ time(r.updated_at) }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
