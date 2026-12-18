<script setup>
import { computed } from 'vue'
import { change, money, month, percent, toCurrency } from '../format.js'
import { t } from '../i18n.js'

const props = defineProps({ kpis: { type: Object, required: true }, previous: { type: Object, default: null } })

// lowerIsBetter marks the figures where a rise is bad news; the others stay neutral
const FIGURES = [
  { key: 'loans' }, { key: 'deposits' }, { key: 'loan_to_deposit', ratio: true, digits: 1 },
  { key: 'npl_ratio', ratio: true, lowerIsBetter: true }, { key: 'overdue_ratio', ratio: true, lowerIsBetter: true },
  { key: 'top10_share', ratio: true, digits: 1 },
]

const tiles = computed(() => FIGURES.map((f) => {
  const now = props.kpis[f.key]
  const before = props.previous?.kpis[f.key]
  // amounts are compared in the currency on screen, each month at its own rate
  const convert = (k) => (f.ratio ? k[f.key] : toCurrency(k[f.key], k))
  const delta = props.previous && change(convert(props.kpis), before === null ? null : convert(props.previous.kpis), f.ratio)
  return {
    key: f.key,
    value: f.ratio ? percent(now, f.digits) : money(convert(props.kpis)),
    delta,
    tone: delta && f.lowerIsBetter && delta.direction ? (delta.direction > 0 ? 'bad' : 'good') : '',
  }
}))
</script>

<template>
  <dl class="tiles">
    <div v-for="tile in tiles" :key="tile.key" class="tile">
      <dt>{{ t(tile.key) }}</dt>
      <dd class="value">{{ tile.value }}</dd>
      <dd v-if="tile.delta" class="delta">
        <span :class="tile.tone">{{ ['▼', '', '▲'][tile.delta.direction + 1] }} {{ tile.delta.text }}</span> <span class="muted">{{ t('versus', { month: month(previous.period, undefined, false) }) }}</span>
      </dd>
    </div>
  </dl>
</template>
