<script setup>
import { prefs, t } from '../i18n.js'
</script>

<template>
  <div class="switch" role="group" :aria-label="t('currency')">
    <button v-for="c in ['SGD', 'CNY']" :key="c" :aria-pressed="prefs.currency === c" @click="prefs.currency = c">{{ c }}</button>
  </div>
</template>
