<script setup>
import { t } from '../i18n.js'
defineProps({ status: { type: String, required: true } })
const icon = { draft: '○', submitted: '◔', returned: '↩', approved: '✓' }
</script>

<template><span class="badge" :class="status"><span aria-hidden="true">{{ icon[status] }}</span> {{ t(status) }}</span></template>
