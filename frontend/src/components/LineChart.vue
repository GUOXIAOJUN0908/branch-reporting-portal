<script setup>
// Lines over time with a shared tooltip. Arrow keys move through the months. The same numbers are in a table below.
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ticks } from '../chart.js'
import { month } from '../format.js'
import { t } from '../i18n.js'

const props = defineProps({
  title: { type: String, required: true },
  periods: { type: Array, required: true },
  series: { type: Array, required: true }, // [{ name, color, values }]
  format: { type: Function, required: true },
  axisFormat: { type: Function, required: true },
  fromZero: { type: Boolean, default: false },
})

const HEIGHT = 230
const PAD = { top: 14, right: 18, bottom: 28, left: 58 }
const box = ref(null)
const width = ref(560)
const active = ref(null)
let observer
onMounted(() => {
  observer = new ResizeObserver(([entry]) => { width.value = Math.max(260, entry.contentRect.width) })
  observer.observe(box.value)
})
onBeforeUnmount(() => observer?.disconnect())

const axis = computed(() => {
  const all = props.series.flatMap((s) => s.values)
  return ticks(props.fromZero ? 0 : Math.min(...all), Math.max(...all))
})
const x = (i) => PAD.left + (i * (width.value - PAD.left - PAD.right)) / Math.max(1, props.periods.length - 1)
const y = (v) => {
  const [low, high] = [axis.value[0], axis.value.at(-1)]
  return PAD.top + ((high - v) / (high - low)) * (HEIGHT - PAD.top - PAD.bottom)
}
const path = (values) => values.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('')
const labelEvery = computed(() => Math.ceil(props.periods.length / Math.max(2, Math.floor((width.value - 76) / 52))))
// count back from the latest month, so that it always has a label
const showLabel = (i) => (props.periods.length - 1 - i) % labelEvery.value === 0

function point(event) {
  const left = event.currentTarget.getBoundingClientRect().left
  const step = (width.value - PAD.left - PAD.right) / Math.max(1, props.periods.length - 1)
  const i = Math.round((event.clientX - left - PAD.left) / step)
  active.value = Math.min(props.periods.length - 1, Math.max(0, i))
}
function key(event) {
  const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key]
  if (!move) return
  event.preventDefault()
  const last = props.periods.length - 1
  active.value = Math.min(last, Math.max(0, (active.value ?? last + (move < 0 ? 1 : 0)) + move))
}
</script>

<template>
  <section class="card">
    <div class="chart-head">
      <h2>{{ title }}</h2>
      <ul class="legend">
        <li v-for="s in series" :key="s.name"><i :style="{ background: s.color }" />{{ s.name }}</li>
      </ul>
    </div>
    <div ref="box" class="plot">
      <svg :width="width" :height="HEIGHT" role="img" :aria-label="title" tabindex="0" @pointermove="point" @pointerdown="point"
           @pointerleave="active = null" @keydown="key" @blur="active = null">
        <g v-for="v in axis" :key="v">
          <line class="grid" :x1="PAD.left" :x2="width - PAD.right" :y1="y(v)" :y2="y(v)" />
          <text class="tick" :x="PAD.left - 8" :y="y(v) + 4" text-anchor="end">{{ axisFormat(v) }}</text>
        </g>
        <template v-for="(p, i) in periods" :key="p">
          <text v-if="showLabel(i)" class="tick" :x="x(i)" :y="HEIGHT - 8" text-anchor="middle">{{ month(p, undefined, false) }}</text>
        </template>
        <line v-if="active !== null" class="cross" :x1="x(active)" :x2="x(active)" :y1="PAD.top" :y2="HEIGHT - PAD.bottom" />
        <template v-for="s in series" :key="s.name">
          <path :d="path(s.values)" fill="none" :stroke="s.color" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
          <circle class="dot" :cx="x(active ?? periods.length - 1)" :cy="y(s.values[active ?? periods.length - 1])" r="4.5" :fill="s.color" />
        </template>
      </svg>
      <div v-if="active !== null" class="tip" role="status"
           :style="x(active) > width / 2 ? { right: `${width - x(active) + 12}px` } : { left: `${x(active) + 12}px` }">
        <strong>{{ month(periods[active]) }}</strong>
        <span v-for="s in series" :key="s.name"><i :style="{ background: s.color }" />{{ s.name }} <b>{{ format(s.values[active]) }}</b></span>
      </div>
    </div>
    <details>
      <summary>{{ t('showTable') }}</summary>
      <table>
        <thead><tr><th>{{ t('month') }}</th><th v-for="s in series" :key="s.name" class="num">{{ s.name }}</th></tr></thead>
        <tbody>
          <tr v-for="(p, i) in periods" :key="p">
            <td>{{ month(p) }}</td><td v-for="s in series" :key="s.name" class="num">{{ format(s.values[i]) }}</td>
          </tr>
        </tbody>
      </table>
    </details>
  </section>
</template>
