<script setup>
import { money, toCurrency } from '../format.js'
import { t } from '../i18n.js'
defineProps({ kpis: { type: Object, required: true } })
</script>

<template>
  <section class="card">
    <h2>{{ t('byCurrency') }}</h2>
    <table>
      <thead><tr><th>{{ t('currency') }}</th><th class="num">{{ t('loans') }}</th><th class="num">{{ t('deposits') }}</th></tr></thead>
      <tbody>
        <tr v-for="c in kpis.by_currency" :key="c.name">
          <td>{{ c.name }}</td><td class="num">{{ money(toCurrency(c.loans, kpis)) }}</td><td class="num">{{ money(toCurrency(c.deposits, kpis)) }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
