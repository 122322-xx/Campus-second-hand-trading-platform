<template>
  <div class="chart-shell" :style="{ height }" v-loading="loading">
    <div ref="chartEl" class="chart-canvas" :class="{ 'is-empty': empty }"></div>
    <div v-if="empty && !loading" class="chart-empty">
      <span>{{ emptyText }}</span>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'

const props = defineProps({
  option: { type: Object, default: () => ({}) },
  height: { type: String, default: '320px' },
  loading: { type: Boolean, default: false },
  empty: { type: Boolean, default: false },
  emptyText: { type: String, default: '暂无可展示的数据' },
})

const chartEl = ref(null)
let chart = null
let resizeObserver = null

function render() {
  if (!chartEl.value || props.empty) return
  if (!chart) {
    chart = echarts.init(chartEl.value, null, { renderer: 'canvas' })
  }
  chart.setOption(props.option || {}, true)
}

function resize() {
  chart?.resize()
}

onMounted(async () => {
  await nextTick()
  render()
  if (chartEl.value && 'ResizeObserver' in window) {
    resizeObserver = new ResizeObserver(() => resize())
    resizeObserver.observe(chartEl.value)
  }
})

watch(
  () => props.option,
  async () => {
    await nextTick()
    if (!props.empty) render()
  },
  { deep: true },
)

watch(
  () => props.empty,
  async (empty) => {
    if (!empty) {
      await nextTick()
      render()
    }
  },
)

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  chart?.dispose()
  chart = null
})
</script>

<style scoped>
.chart-shell {
  position: relative;
  width: 100%;
  min-height: 220px;
  overflow: hidden;
  border-radius: 14px;
}
.chart-canvas {
  width: 100%;
  height: 100%;
  transition: opacity 0.2s ease;
}
.chart-canvas.is-empty {
  opacity: 0;
}
.chart-empty {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  color: var(--bc-muted);
  font-size: 13px;
  background: rgba(255, 253, 248, 0.55);
  border-radius: 14px;
}
</style>
