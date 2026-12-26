<template>
  <span class="status-pill" :class="`tone-${tone}`">
    <span class="status-dot" aria-hidden="true"></span>
    <span>{{ label }}</span>
  </span>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  tone: { type: String, default: 'neutral' },
})
</script>

<style scoped>
.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  line-height: 1;
  white-space: nowrap;
  color: var(--pill-color);
  background: var(--pill-bg);
  border: 1px solid var(--pill-border);
}
.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.8;
}
.tone-success {
  --pill-color: #246b4d;
  --pill-bg: #eaf5ee;
  --pill-border: #c6e2d0;
}
.tone-warning {
  --pill-color: #93610d;
  --pill-bg: #fbf3df;
  --pill-border: #f0d9a8;
}
.tone-info {
  --pill-color: #225f83;
  --pill-bg: #eaf3f8;
  --pill-border: #c7dfeb;
}
.tone-neutral {
  --pill-color: #52615c;
  --pill-bg: #eef1ed;
  --pill-border: #d8dfd9;
}
.tone-muted {
  --pill-color: #77827d;
  --pill-bg: #f3f2ed;
  --pill-border: #e1ded4;
}
.tone-danger {
  --pill-color: #9d3d37;
  --pill-bg: #faecea;
  --pill-border: #efc9c4;
}
</style>
