<script setup>
import { computed } from 'vue'
import { money, percent, toCurrency } from '../format.js'
import { t } from '../i18n.js'

const props = defineProps({ title: { type: String, required: true }, items: { type: Array, required: true }, kpis: { type: Object, required: true } })
const largest = computed(() => Math.max(...props.items.map((i) => i.loans), 1))
</script>

<template>
  <section class="card">
    <h2>{{ title }}</h2>
    <table class="bars">
      <tbody>
        <tr v-for="i in items" :key="i.name">
          <th scope="row">{{ t(i.name) }}</th>
          <td class="track"><div class="bar" :style="{ width: `${(i.loans / largest) * 100}%` }" /></td>
          <td class="num">{{ money(toCurrency(i.loans, kpis)) }}</td>
          <td class="num muted">{{ percent(kpis.loans ? i.loans / kpis.loans : null, 1) }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
