<template>
  <div class="empty-state">
    <span class="empty-icon" aria-hidden="true">
      <slot name="icon">
        <el-icon :size="30"><Reading /></el-icon>
      </slot>
    </span>
    <h3>{{ title }}</h3>
    <p v-if="description">{{ description }}</p>
    <div v-if="$slots.default" class="empty-action">
      <slot />
    </div>
  </div>
</template>

<script setup>
import { Reading } from '@element-plus/icons-vue'

defineProps({
  title: { type: String, default: '暂时没有内容' },
  description: { type: String, default: '' },
})
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 54px 20px;
  text-align: center;
  border: 1px dashed rgba(31, 42, 36, 0.18);
  border-radius: var(--bc-radius-md);
  background:
    radial-gradient(circle at 50% 0%, rgba(255, 255, 255, 0.86), transparent 65%),
    rgba(255, 253, 248, 0.58);
}
.empty-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  margin-bottom: 18px;
  border-radius: 22px;
  color: var(--bc-primary);
  background: #edf4ef;
  transform: rotate(-4deg);
}
h3 {
  margin: 0;
  font-family: var(--bc-font-heading);
  font-size: 21px;
  color: var(--bc-ink);
}
p {
  max-width: 440px;
  margin: 10px 0 0;
  color: var(--bc-muted);
  line-height: 1.8;
  font-size: 14px;
}
.empty-action {
  margin-top: 22px;
}
</style>
