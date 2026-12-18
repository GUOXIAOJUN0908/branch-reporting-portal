<script setup>
import { reactive, ref, watch } from 'vue'
import { api } from '../api.js'
import { cents } from '../format.js'
import { errorText, t } from '../i18n.js'

const props = defineProps({ reportId: { type: Number, required: true }, issues: { type: Array, required: true }, editable: Boolean })
const emit = defineEmits(['saved'])
const notes = reactive({})
const justSaved = ref(null)
const error = ref('')
watch(() => props.issues, (issues) => issues.forEach((i) => { notes[i.id] ??= i.note }), { immediate: true })

function title(i) {
  if (i.kind === 'grade_mismatch') return t('grade_mismatch', { ...i, grade: t(i.grade) })
  const gap = i.file_cents - i.ledger_cents
  return t('ledger_break', { item: t(i.item), currency: i.currency, gap: cents(Math.abs(gap)), direction: t(gap > 0 ? 'higher' : 'lower') })
}
const explain = (i) => (i.kind === 'grade_mismatch' ? t('gradeRule') : t('fileAndLedger', { file: cents(i.file_cents), ledger: cents(i.ledger_cents) }))

async function save(i) {
  error.value = ''
  try {
    await api('PUT', `/reports/${props.reportId}/issues/${i.id}`, { note: notes[i.id] })
    justSaved.value = i.id
    emit('saved')
  } catch (e) {
    error.value = e.code
  }
}
</script>

<template>
  <section class="card">
    <h2>{{ t('checks') }}</h2>
    <p v-if="!issues.length"><span class="good" aria-hidden="true">✓</span> {{ t('noIssues') }}</p>
    <p v-else-if="editable" class="muted">{{ t('explainAll') }}</p>
    <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
    <ul class="issues">
      <li v-for="i in issues" :key="i.id">
        <strong><span class="warn" aria-hidden="true">▲</span> {{ title(i) }}</strong>
        <span class="muted">{{ explain(i) }}</span>
        <form v-if="editable" @submit.prevent="save(i)">
          <input v-model="notes[i.id]" maxlength="500" :aria-label="t('explanation')" :placeholder="t('explanation')" @input="justSaved = null" />
          <button>{{ t('save') }}</button>
          <span v-if="justSaved === i.id" class="good" role="status">✓ {{ t('saved') }}</span>
        </form>
        <span v-else>{{ t('explanation') }}: {{ i.note || t('notExplained') }}</span>
      </li>
    </ul>
  </section>
</template>
