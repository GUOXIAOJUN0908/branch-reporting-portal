<script setup>
import { computed, ref, watch } from 'vue'
import { api } from '../api.js'
import ActivityTable from '../components/ActivityTable.vue'
import BarList from '../components/BarList.vue'
import CurrencySwitch from '../components/CurrencySwitch.vue'
import CurrencyTable from '../components/CurrencyTable.vue'
import IssueList from '../components/IssueList.vue'
import KpiTiles from '../components/KpiTiles.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { month } from '../format.js'
import { errorText, t } from '../i18n.js'
import { session } from '../session.js'

const props = defineProps({ id: { type: String, required: true } })
const report = ref(null)
const comment = ref('')
const error = ref('')
const busy = ref(false)

const isOpen = computed(() => ['draft', 'returned'].includes(report.value?.status))
const canEdit = computed(() => isOpen.value && session.user?.role === 'maker')
const canDecide = computed(() => report.value?.status === 'submitted' && session.user?.role === 'checker')
const unexplained = computed(() => report.value?.issues.some((i) => !i.note))

async function load() {
  try { report.value = await api('GET', `/reports/${props.id}`) } catch (e) { error.value = e.code }
}
async function act(step, body) {
  busy.value = true
  error.value = ''
  try {
    await api('POST', `/reports/${props.id}/${step}`, body)
    comment.value = ''
    await load()
  } catch (e) {
    error.value = e.code
  } finally {
    busy.value = false
  }
}
// the server compares the submission number, so a newer version cannot be approved by accident
const decide = (step) => act(step, { submission: report.value.submission, comment: comment.value })
watch(() => props.id, () => { report.value = null; error.value = ''; load() }, { immediate: true })
</script>

<template>
  <p v-if="!report && !error">{{ t('loading') }}</p>
  <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
  <template v-if="report">
    <div class="page-head">
      <div>
        <h1>{{ month(report.period) }} <StatusBadge :status="report.status" /></h1>
        <p class="muted">{{ t('rowsRead', { ...report.rows, date: report.fx_date }) }}</p>
      </div>
      <div class="actions">
        <CurrencySwitch />
        <a class="button" :href="`/api/reports/${report.id}/export.xlsx`" download>{{ t('excel') }}</a>
      </div>
    </div>

    <p v-if="report.status === 'returned'" class="notice">{{ t('returnedBy', { name: report.decided_by, comment: report.comment }) }}</p>
    <p v-else-if="report.status === 'submitted'" class="notice">{{ t('waitingFor', { name: report.submitted_by }) }}</p>
    <p v-else-if="report.status === 'approved'" class="notice">
      {{ t('approvedBy', { name: report.decided_by }) }}<template v-if="report.comment">: {{ report.comment }}</template>
    </p>

    <IssueList :report-id="report.id" :issues="report.issues" :editable="canEdit" @saved="load" />

    <div v-if="canEdit" class="card actions">
      <button class="primary" :disabled="busy || unexplained" @click="act('submit')">{{ t('submit') }}</button>
      <RouterLink class="button" :to="{ path: '/reports/new', query: { period: report.period } }">{{ t('replaceFiles') }}</RouterLink>
      <span v-if="unexplained" class="muted">{{ errorText('issues_not_explained') }}</span>
    </div>
    <form v-if="canDecide" class="card decide" @submit.prevent>
      <label>{{ t('comment') }}<input v-model="comment" maxlength="500" :placeholder="t('commentHint')" /></label>
      <div class="actions">
        <button type="button" class="primary" :disabled="busy" @click="decide('approve')">{{ t('approve') }}</button>
        <button type="button" :disabled="busy || !comment.trim()" @click="decide('return')">{{ t('sendBack') }}</button>
      </div>
    </form>

    <KpiTiles :kpis="report.kpis" :previous="report.previous" />
    <div class="two">
      <BarList :title="t('byIndustry')" :items="report.kpis.by_industry" :kpis="report.kpis" />
      <BarList :title="t('byGrade')" :items="report.kpis.by_grade" :kpis="report.kpis" />
      <CurrencyTable :kpis="report.kpis" />
      <BarList :title="t('top10_share')" :items="report.kpis.top10.map((c) => ({ name: c.customer, loans: c.loans }))" :kpis="report.kpis" />
    </div>
    <section class="card wide-table history"><h2>{{ t('history') }}</h2><ActivityTable :rows="report.history" /></section>
  </template>
</template>
