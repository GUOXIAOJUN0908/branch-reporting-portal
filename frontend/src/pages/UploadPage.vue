<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import { errorText, t } from '../i18n.js'

const COLUMNS = {
  loans: 'loan_id, customer, industry, currency, balance, days_past_due, grade',
  deposits: 'account_id, customer, type, currency, balance',
  ledger: 'item, currency, balance',
}
const route = useRoute()
const router = useRouter()
const period = ref(/^\d{4}-\d{2}$/.test(route.query.period) ? route.query.period : lastMonth())
const files = reactive({ loans: null, deposits: null, ledger: null })
const problem = ref(null)
const busy = ref(false)

function lastMonth() {
  const d = new Date()
  d.setDate(0) // the last day of the previous month
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

async function send() {
  busy.value = true
  problem.value = null
  const form = new FormData()
  form.append('period', period.value)
  for (const name in files) form.append(name, files[name])
  try {
    const { id } = await api('POST', '/reports', form)
    router.push(`/reports/${id}`)
  } catch (e) {
    problem.value = e.detail
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <h1>{{ t('uploadMonth') }}</h1>
  <p class="muted">{{ t('uploadIntro') }}</p>
  <form class="card form" @submit.prevent="send">
    <label>{{ t('month') }}<input v-model="period" type="month" pattern="\d{4}-\d{2}" placeholder="2026-11" required /></label>
    <label v-for="(columns, name) in COLUMNS" :key="name">
      {{ t(`${name}File`) }}
      <input type="file" accept=".csv,text/csv" required :name="name" @change="files[name] = $event.target.files[0]" />
      <small class="muted">{{ t('columns') }}: {{ columns }}</small>
    </label>
    <button class="primary" :disabled="busy">{{ busy ? t('uploading') : t('upload') }}</button>
  </form>
  <section v-if="problem" role="alert">
    <p class="error">
      {{ problem.code !== 'file_errors' ? errorText(problem.code) : problem.total === 1 ? t('oneMistake') : t('mistakes', { n: problem.total }) }}
      <template v-if="problem.errors && problem.total > problem.errors.length">{{ t('shownFirst', { n: problem.errors.length }) }}</template>
    </p>
    <div v-if="problem.errors" class="card wide-table">
      <table>
        <thead><tr><th>{{ t('file') }}</th><th class="num">{{ t('line') }}</th><th>{{ t('column') }}</th><th>{{ t('problem') }}</th><th>{{ t('value') }}</th></tr></thead>
        <tbody>
          <tr v-for="(e, i) in problem.errors" :key="i">
            <td>{{ t(`${e.file}File`) }}</td><td class="num">{{ e.line || '–' }}</td><td><code>{{ e.column }}</code></td>
            <td>{{ errorText(e.code) }}</td><td>{{ e.value }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
