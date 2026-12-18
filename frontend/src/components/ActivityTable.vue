<script setup>
import { month, time } from '../format.js'
import { t } from '../i18n.js'

const detail = (r) => {
  if (r.action !== 'upload') return r.detail
  const [loans, deposits] = r.detail.match(/\d+/g)
  return t('uploaded', { loans, deposits })
}
defineProps({ rows: { type: Array, required: true }, withMonth: Boolean })
</script>

<template>
  <table class="activity">
    <thead>
      <tr><th>{{ t('when') }}</th><th>{{ t('who') }}</th><th>{{ t('action') }}</th><th v-if="withMonth">{{ t('month') }}</th><th>{{ t('detail') }}</th></tr>
    </thead>
    <tbody>
      <tr v-for="(r, i) in rows" :key="i">
        <td class="nowrap">{{ time(r.at) }}</td><td class="nowrap">{{ r.user }}</td><td class="nowrap">{{ t(`act_${r.action}`) }}</td>
        <td v-if="withMonth" class="nowrap">{{ month(r.period) }}</td><td>{{ detail(r) }}</td>
      </tr>
    </tbody>
  </table>
</template>
