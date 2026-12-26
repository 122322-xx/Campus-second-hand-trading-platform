<template>
  <div class="acceptance-navigator">
    <div class="acceptance-head">
      <div>
        <p class="eyebrow">S1 — S21</p>
        <h2>验收导航</h2>
        <p class="acceptance-intro">
          按验收点找到页面入口。标签页会直接切到对应面板；由其他棒次负责、当前页面只提供证据说明的验收点会弹出详细提示。
        </p>
      </div>
      <span class="source-pill"><el-icon><Promotion /></el-icon>BOOKCYCLE CHECKLIST</span>
    </div>
    <div class="acceptance-grid">
      <button
        v-for="point in points"
        :key="point.id"
        type="button"
        class="acceptance-card"
        :class="[`owner-${point.owner.toLowerCase()}`, { 'is-disabled': disabledFor(point) }]"
        :disabled="disabledFor(point)"
        @click="open(point)"
      >
        <span class="acceptance-top">
          <span class="acceptance-code">{{ point.id }}</span>
          <span class="acceptance-owner">{{ OWNER_LABELS[point.owner] || point.owner }}</span>
        </span>
        <strong>{{ point.title }}</strong>
        <span class="acceptance-desc">{{ point.description }}</span>
        <span class="acceptance-bottom">
          <span>{{ disabledFor(point) ? '需学生账号体验' : point.actionLabel }}</span>
          <el-icon><ArrowRight /></el-icon>
        </span>
        <span v-if="point.pending" class="acceptance-pending">待 {{ point.pending }} 接续</span>
      </button>
    </div>
    <p class="acceptance-footnote">
      入口会调用真实后端接口；证据文件、SQL 原文和命令行记录以仓库 <code>docs/acceptance.md</code> 为准。
    </p>
  </div>
</template>

<script setup>
import { ElMessageBox } from 'element-plus'
import { ArrowRight, Promotion } from '@element-plus/icons-vue'
import { OWNER_LABELS } from '@/config/acceptance'
import { useAuth } from '@/stores/auth'

defineProps({
  points: { type: Array, required: true },
})

const emit = defineEmits(['navigate'])
const auth = useAuth()

function disabledFor(point) {
  return Boolean(point.needsStudent) && !auth.isStudent.value
}

async function open(point) {
  if (disabledFor(point)) return
  if (point.target.type === 'info') {
    await ElMessageBox.alert(point.target.detail, `${point.id} · ${point.title}`, {
      confirmButtonText: '知道了',
      type: 'info',
    }).catch(() => {})
    return
  }
  emit('navigate', point.target)
}
</script>

<style scoped>
.acceptance-navigator {
  margin-top: 28px;
}
.acceptance-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 17px;
}
.acceptance-head .eyebrow {
  margin-bottom: 5px;
}
.acceptance-head h2 {
  margin: 0;
  font-size: 24px;
}
.acceptance-intro {
  max-width: 690px;
  margin: 7px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.75;
}
.acceptance-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 11px;
}
.acceptance-card {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  min-height: 158px;
  padding: 15px 16px 13px;
  color: var(--bc-ink-soft);
  font: inherit;
  text-align: left;
  background: rgba(255, 253, 248, 0.78);
  border: 1px solid var(--bc-border);
  border-radius: 13px;
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}
.acceptance-card:hover {
  border-color: rgba(31, 111, 92, 0.3);
  box-shadow: 0 10px 24px rgba(31, 42, 36, 0.07);
  transform: translateY(-1px);
}
.acceptance-card:disabled {
  cursor: not-allowed;
  opacity: 0.58;
}
.acceptance-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  margin-bottom: 4px;
}
.acceptance-code {
  display: inline-grid;
  place-items: center;
  min-width: 34px;
  height: 23px;
  padding: 0 7px;
  color: var(--bc-primary-deep);
  font-family: 'Segoe UI', sans-serif;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.04em;
  background: var(--bc-primary-soft);
  border-radius: 6px;
}
.acceptance-owner {
  color: var(--bc-muted-light);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.06em;
}
.acceptance-card strong {
  font-family: var(--bc-font-heading);
  font-size: 17px;
  line-height: 1.35;
}
.acceptance-desc {
  display: -webkit-box;
  flex: 1;
  overflow: hidden;
  color: var(--bc-muted);
  font-size: 10.5px;
  line-height: 1.65;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}
.acceptance-bottom {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  padding-top: 8px;
  margin-top: 4px;
  color: var(--bc-primary);
  font-size: 10.5px;
  font-weight: 700;
  border-top: 1px solid var(--bc-border);
}
.acceptance-bottom .el-icon {
  margin-left: auto;
}
.acceptance-pending {
  position: absolute;
  top: 46px;
  right: 13px;
  padding: 3px 6px;
  color: #8a5b15;
  font-size: 9px;
  font-weight: 700;
  background: var(--bc-accent-soft);
  border-radius: 5px;
}
.owner-c .acceptance-code {
  color: #fff8ec;
  background: var(--bc-primary);
}
.owner-c {
  border-color: rgba(31, 111, 92, 0.23);
}
.owner-d .acceptance-code {
  color: #8a5b15;
  background: var(--bc-accent-soft);
}
.acceptance-footnote {
  margin: 14px 0 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.7;
}
.acceptance-footnote code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  background: rgba(31, 111, 92, 0.06);
  border-radius: 4px;
  padding: 2px 4px;
}
@media (max-width: 1000px) {
  .acceptance-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (max-width: 620px) {
  .acceptance-head {
    flex-direction: column;
  }
  .acceptance-grid {
    grid-template-columns: 1fr;
  }
  .acceptance-card {
    min-height: 0;
  }
  .acceptance-desc {
    flex: none;
  }
}
</style>
