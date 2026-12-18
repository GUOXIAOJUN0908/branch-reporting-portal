<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api.js'
import BarList from '../components/BarList.vue'
import CurrencySwitch from '../components/CurrencySwitch.vue'
import CurrencyTable from '../components/CurrencyTable.vue'
import KpiTiles from '../components/KpiTiles.vue'
import LineChart from '../components/LineChart.vue'
import { money, month, percent, shortMoney, toCurrency } from '../format.js'
import { errorText, t } from '../i18n.js'

const months = ref(null)
const error = ref('')
onMounted(async () => {
  try { months.value = await api('GET', '/dashboard') } catch (e) { error.value = e.code }
})

const latest = computed(() => months.value?.at(-1))
const line = (key, color) => ({ name: t(key), color, values: months.value.map((m) => m.kpis[key]) })
const balances = computed(() => [['loans', 'var(--series-1)'], ['deposits', 'var(--series-2)']].map(([key, color]) => ({
  name: t(key), color, values: months.value.map((m) => toCurrency(m.kpis[key], m.kpis)),
})))
const quality = computed(() => [line('npl_ratio', 'var(--series-1)'), line('overdue_ratio', 'var(--series-2)')])
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ errorText(error) }}</p>
  <p v-else-if="!months">{{ t('loading') }}</p>
  <p v-else-if="!latest">{{ t('noMonths') }}</p>
  <template v-else>
    <div class="page-head">
      <div>
        <h1>{{ month(latest.period) }}</h1>
        <p class="muted">{{ t('approvedOnly', { date: latest.fx_date, rate: latest.kpis.units_per_sgd.CNY }) }}</p>
      </div>
      <CurrencySwitch />
    </div>
    <KpiTiles :kpis="latest.kpis" :previous="months.at(-2)" />
    <div class="two">
      <LineChart :title="t('balances')" :periods="months.map((m) => m.period)" :series="balances" :format="money" :axis-format="shortMoney" />
      <LineChart :title="t('quality')" :periods="months.map((m) => m.period)" :series="quality" :format="percent"
                 :axis-format="(v) => percent(v, 1)" from-zero />
      <BarList :title="t('byIndustry')" :items="latest.kpis.by_industry" :kpis="latest.kpis" />
      <CurrencyTable :kpis="latest.kpis" />
    </div>
  </template>
</template>
