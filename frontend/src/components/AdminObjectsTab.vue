<template>
  <div class="objects-tab">
    <div class="object-summary">
      <div class="summary-card">
        <span class="summary-icon"><el-icon><View /></el-icon></span>
        <div><strong>{{ views.length }}</strong><span>视图 VIEW</span></div>
      </div>
      <div class="summary-card">
        <span class="summary-icon"><el-icon><Operation /></el-icon></span>
        <div><strong>{{ procedures.length }}</strong><span>存储过程 ROUTINE</span></div>
      </div>
      <div class="summary-card">
        <span class="summary-icon"><el-icon><Promotion /></el-icon></span>
        <div><strong>{{ triggers.length }}</strong><span>触发器 TRIGGER</span></div>
      </div>
      <p class="summary-note">
        对象清单来自 <code>information_schema</code>，按当前应用账号的可见范围统计。
      </p>
    </div>

    <div class="objects-grid">
      <section class="panel object-panel object-panel--views" v-loading="loading">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">S4 · S5 · S6 · S7</p>
            <h2>视图</h2>
          </div>
          <span class="source-pill"><el-icon><View /></el-icon>VIEWS</span>
        </div>
        <p class="panel-desc">
          <code>v_available_listing</code> 供卖家改价；<code>v_public_listing</code> 供公开搜索；<code>v_course_price_stats</code> 供统计页；<code>v_ai_price_sample</code> 供 AI 估价。
        </p>
        <div v-if="views.length" class="object-list">
          <div v-for="view in views" :key="view.name" class="object-row object-row--view">
            <div class="object-main">
              <code>{{ view.name }}</code>
              <span>{{ viewNotes[view.name] || '业务/验收支撑视图' }}</span>
            </div>
            <span class="updatable-tag" :class="{ 'is-readonly': !isUpdatable(view.updatable) }">
              {{ isUpdatable(view.updatable) ? '可更新' : '只读' }}
            </span>
          </div>
        </div>
        <p v-else class="object-empty">没有返回视图信息，请确认当前账号的 SELECT 权限。</p>
      </section>

      <section class="panel object-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">S15</p>
            <h2>存储过程</h2>
          </div>
          <span class="source-pill"><el-icon><Operation /></el-icon>ROUTINES</span>
        </div>
        <p class="panel-desc">预约占用、订单状态迁移和超时释放都通过存储过程完成，应用层不直接拼接状态流转 SQL。</p>
        <div v-if="procedures.length" class="object-list">
          <div v-for="procedure in procedures" :key="procedure.name" class="object-row">
            <div class="object-main">
              <code>{{ procedure.name }}</code>
              <span>{{ procedureNotes[procedure.name] || '数据库例程' }}</span>
            </div>
            <span class="routine-tag">CALL</span>
          </div>
        </div>
        <p v-else class="object-empty">没有返回存储过程信息。</p>
      </section>

      <section class="panel object-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">S16</p>
            <h2>触发器</h2>
          </div>
          <span class="source-pill"><el-icon><Clock /></el-icon>TRIGGERS</span>
        </div>
        <p class="panel-desc">订单事件、评价完成校验和价格变更审计由触发器写入，业务接口只负责提交状态变更。</p>
        <div v-if="triggers.length" class="object-list">
          <div v-for="trigger in triggers" :key="trigger.name" class="object-row">
            <div class="object-main">
              <code>{{ trigger.name }}</code>
              <span>挂载于 {{ trigger.table_name || '—' }}</span>
            </div>
            <span class="routine-tag">FIRE</span>
          </div>
        </div>
        <p v-else class="object-empty">
          当前账号看不到触发器元数据。常见原因是应用账号没有 <code>TRIGGER</code> 权限；可改用管理员账号或查看 B 的证据文件。
        </p>
      </section>
    </div>

    <div class="object-note">
      <el-icon><InfoFilled /></el-icon>
      <p>
        如果对象数量和 B/C 文档不一致，以数据库实际状态为准；可在本页看到创建结果，或在「事件与审计」看到运行时留痕。不要用前端静态列表替代这里的数据。
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import {
  Clock,
  InfoFilled,
  Operation,
  Promotion,
  View,
} from '@element-plus/icons-vue'

const props = defineProps({
  acceptance: { type: Object, default: null },
  loading: { type: Boolean, default: false },
})

const viewNotes = {
  v_available_listing: '可更新视图，卖家改价的唯一入口（S7）',
  v_public_listing: '公开挂牌视图，隐去学号与手机号（S5 / S6）',
  v_course_price_stats: '课程 × 成色成交价聚合视图（S6）',
  v_ai_price_sample: 'AI 估价使用的脱敏成交/挂牌样本',
}
const procedureNotes = {
  sp_claim_listing: '幂等预约、占用挂牌、写入订单与事件',
  sp_change_order_status: '确认 / 完成 / 取消的状态迁移与事件',
  sp_expire_reservations: '扫描超时预约并释放挂牌',
}

const views = computed(() => props.acceptance?.views || [])
const procedures = computed(() => props.acceptance?.procedures || [])
const triggers = computed(() => props.acceptance?.triggers || [])

function isUpdatable(value) {
  return String(value || '').toUpperCase() === 'YES'
}
</script>

<style scoped>
.object-summary {
  display: flex;
  align-items: stretch;
  gap: 14px;
  margin-bottom: 20px;
}
.summary-card {
  display: flex;
  align-items: center;
  gap: 11px;
  min-width: 152px;
  padding: 15px 17px;
  background: rgba(255, 253, 248, 0.8);
  border: 1px solid var(--bc-border);
  border-radius: 13px;
}
.summary-icon {
  display: inline-grid;
  place-items: center;
  width: 34px;
  height: 34px;
  color: var(--bc-primary);
  font-size: 16px;
  background: var(--bc-primary-soft);
  border-radius: 10px;
}
.summary-card div {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.summary-card strong {
  font-family: var(--bc-font-heading);
  font-size: 25px;
  line-height: 1.1;
}
.summary-card span:not(.summary-icon) {
  color: var(--bc-muted);
  font-size: 10px;
}
.summary-note {
  flex: 1;
  align-self: center;
  margin: 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.7;
}
.summary-note code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
.objects-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.9fr) minmax(0, 0.9fr);
  gap: 18px;
}
.object-panel {
  min-width: 0;
  padding: 22px 22px 18px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 9px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 21px;
}
.panel-desc {
  margin: 0 0 15px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.72;
}
.panel-desc code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10px;
}
.object-list {
  display: flex;
  flex-direction: column;
}
.object-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 0;
  border-bottom: 1px solid var(--bc-border);
}
.object-row:last-child {
  border-bottom: 0;
}
.object-main {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.object-main code {
  color: var(--bc-primary-deep);
  font-family: Consolas, 'Courier New', monospace;
  font-size: 11px;
  overflow-wrap: anywhere;
}
.object-main span {
  color: var(--bc-muted);
  font-size: 10.5px;
  line-height: 1.6;
}
.updatable-tag,
.routine-tag {
  flex: none;
  padding: 3px 6px;
  color: var(--bc-primary);
  font-family: Consolas, monospace;
  font-size: 9px;
  font-weight: 700;
  background: var(--bc-primary-soft);
  border-radius: 5px;
}
.updatable-tag.is-readonly {
  color: var(--bc-muted);
  background: rgba(31, 42, 36, 0.055);
}
.object-empty {
  margin: 0;
  padding: 15px 0;
  color: var(--bc-muted);
  font-size: 11.5px;
  line-height: 1.75;
}
.object-empty code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
.object-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 16px 2px 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.object-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.object-note p {
  margin: 0;
}
@media (max-width: 1000px) {
  .objects-grid {
    grid-template-columns: 1fr 1fr;
  }
  .object-panel--views {
    grid-column: 1 / -1;
  }
}
@media (max-width: 720px) {
  .object-summary {
    flex-wrap: wrap;
  }
  .summary-note {
    flex-basis: 100%;
  }
  .objects-grid {
    grid-template-columns: 1fr;
  }
  .object-panel {
    padding: 19px;
  }
  .object-panel--views {
    grid-column: auto;
  }
}
</style>
