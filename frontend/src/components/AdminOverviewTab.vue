<template>
  <div class="overview-tab">
    <div class="count-grid" aria-label="数据库验收计数">
      <article v-for="card in countCards" :key="card.label" class="count-card">
        <span class="count-icon"><el-icon><component :is="card.icon" /></el-icon></span>
        <div>
          <strong>{{ loading || !acceptance ? '—' : formatNumber(card.value) }}</strong>
          <span>{{ card.label }}</span>
        </div>
      </article>
    </div>

    <div class="overview-two-col">
      <section class="panel session-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">DATABASE SESSION</p>
            <h2>本次连接的数据库环境</h2>
          </div>
          <span class="source-pill"><el-icon><DataBoard /></el-icon>LIVE</span>
        </div>
        <p class="panel-desc">这些值由 <code>/api/admin/acceptance</code> 在查询时从 MySQL 当前会话读取，不是配置里的静态文案。</p>
        <dl class="session-list">
          <div>
            <dt>MySQL 版本</dt>
            <dd>{{ session.mysql_version || '—' }}</dd>
          </div>
          <div>
            <dt>事务隔离级别</dt>
            <dd>{{ session.isolation_level || '—' }}</dd>
          </div>
          <div>
            <dt>应用连接账号</dt>
            <dd><code>{{ session.account || '—' }}</code></dd>
          </div>
          <div>
            <dt>验收中心访问角色</dt>
            <dd>ADMIN / AUDITOR</dd>
          </div>
        </dl>
        <p class="session-note">
          <el-icon><Lock /></el-icon>
          本页只读查询业务对象，不提供任意 SQL 输入；导入、释放和并发演示都走受控 API。
        </p>
      </section>

      <section class="panel quick-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">QUICK ACTIONS</p>
            <h2>老师验收时的快捷入口</h2>
          </div>
        </div>
        <p class="panel-desc">
          S1—S21 的入口都在下方验收导航里。这里保留最常用的四个动作，避免在长列表中来回找。
        </p>
        <div class="quick-list">
          <button type="button" class="quick-link" @click="emit('navigate', { type: 'tab', value: 'objects' })">
            <span class="quick-index">01</span>
            <span><strong>数据库对象</strong><small>视图、存储过程、触发器</small></span>
            <el-icon><ArrowRight /></el-icon>
          </button>
          <button type="button" class="quick-link" @click="emit('navigate', { type: 'tab', value: 'events' })">
            <span class="quick-index">02</span>
            <span><strong>事件与审计</strong><small>订单时间线、改价与导入留痕</small></span>
            <el-icon><ArrowRight /></el-icon>
          </button>
          <button type="button" class="quick-link" @click="emit('navigate', { type: 'route', route: { name: 'insights' } })">
            <span class="quick-index">03</span>
            <span><strong>数据查询页</strong><small>S3 / S6 的视图与窗口函数</small></span>
            <el-icon><ArrowRight /></el-icon>
          </button>
          <button
            type="button"
            class="quick-link"
            :disabled="!canWrite"
            @click="expire"
          >
            <span class="quick-index">04</span>
            <span>
              <strong>{{ expireLoading ? '正在扫描超时预约…' : '释放超时预约' }}</strong>
              <small>{{ canWrite ? '调用 sp_expire_reservations' : '审计员只读' }}</small>
            </span>
            <el-icon><Refresh /></el-icon>
          </button>
        </div>
        <p class="quick-footnote">管理员账号可以执行第四项；审计员只能查看。</p>
      </section>
    </div>

    <section class="panel acceptance-panel">
      <AcceptanceNavigator :points="ACCEPTANCE_POINTS" @navigate="(target) => emit('navigate', target)" />
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowRight,
  ChatDotRound,
  Clock,
  DataBoard,
  EditPen,
  Lock,
  Reading,
  Refresh,
  Tickets,
  User,
} from '@element-plus/icons-vue'
import AcceptanceNavigator from '@/components/AcceptanceNavigator.vue'
import { adminApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { ACCEPTANCE_POINTS } from '@/config/acceptance'
import { formatNumber } from '@/utils/format'

const props = defineProps({
  acceptance: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  canWrite: { type: Boolean, default: false },
})

const emit = defineEmits(['navigate', 'refresh'])
const expireLoading = ref(false)

const session = computed(() => props.acceptance?.session || {})

const countCards = computed(() => {
  const counts = props.acceptance?.counts || {}
  return [
    { label: '学生账号', value: counts.students, icon: User },
    { label: '挂牌', value: counts.listings, icon: Reading },
    { label: '订单', value: counts.orders, icon: Tickets },
    { label: '评价', value: counts.reviews, icon: ChatDotRound },
    { label: '订单事件', value: counts.events, icon: Clock },
    { label: '改价审计', value: counts.price_changes, icon: EditPen },
  ]
})

async function expire() {
  if (!props.canWrite || expireLoading.value) return
  try {
    await ElMessageBox.confirm(
      '会扫描待确认的预约，将超过确认时间仍未确认的订单标记为超时，并释放挂牌。确定现在执行吗？',
      '释放超时预约',
      {
        confirmButtonText: '执行释放',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  expireLoading.value = true
  try {
    const result = await adminApi.expire()
    ElMessage.success(`已释放 ${result.expired_orders ?? 0} 笔超时预约`)
    emit('refresh')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '释放超时预约失败，请稍后重试'))
  } finally {
    expireLoading.value = false
  }
}
</script>

<style scoped>
.count-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 22px;
}
.count-card {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-height: 92px;
  padding: 16px 13px;
  background: rgba(255, 253, 248, 0.82);
  border: 1px solid var(--bc-border);
  border-radius: 13px;
}
.count-icon {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 31px;
  height: 31px;
  color: var(--bc-primary);
  font-size: 15px;
  background: var(--bc-primary-soft);
  border-radius: 9px;
}
.count-card div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.count-card strong {
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 25px;
  line-height: 1.1;
}
.count-card span:not(.count-icon) {
  color: var(--bc-muted);
  font-size: 10px;
  white-space: nowrap;
}
.overview-two-col {
  display: grid;
  grid-template-columns: minmax(0, 1.02fr) minmax(0, 0.98fr);
  gap: 20px;
}
.session-panel,
.quick-panel {
  padding: 24px 25px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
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
  margin: 0 0 18px;
  color: var(--bc-muted);
  font-size: 11.5px;
  line-height: 1.75;
}
.panel-desc code {
  color: var(--bc-primary-deep);
  font-size: 10px;
  background: rgba(31, 111, 92, 0.07);
  border-radius: 4px;
  padding: 2px 4px;
}
.session-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 20px;
  margin: 0;
}
.session-list div {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--bc-border);
}
.session-list dt {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.session-list dd {
  margin: 0;
  overflow-wrap: anywhere;
  color: var(--bc-ink-soft);
  font-size: 12px;
  font-weight: 600;
}
.session-list code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 11px;
}
.session-note {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 16px 0 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.7;
}
.session-note .el-icon {
  flex: none;
  margin-top: 2px;
  color: var(--bc-primary);
}
.quick-list {
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.quick-link {
  display: flex;
  align-items: center;
  gap: 11px;
  width: 100%;
  padding: 10px 11px;
  color: inherit;
  font: inherit;
  text-align: left;
  background: rgba(31, 42, 36, 0.025);
  border: 1px solid transparent;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease;
}
.quick-link:hover {
  background: var(--bc-primary-soft);
  border-color: rgba(31, 111, 92, 0.12);
}
.quick-link:disabled {
  cursor: not-allowed;
  opacity: 0.58;
}
.quick-index {
  color: var(--bc-accent);
  font-family: Georgia, serif;
  font-size: 12px;
  font-style: italic;
}
.quick-link > span:nth-child(2) {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
}
.quick-link strong {
  font-size: 12px;
}
.quick-link small {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.quick-link .el-icon {
  color: var(--bc-primary);
}
.quick-footnote {
  margin: 15px 0 0;
  color: var(--bc-muted-light);
  font-size: 10px;
}
.acceptance-panel {
  padding: 22px 25px 21px;
  margin-top: 20px;
}
.acceptance-panel :deep(.acceptance-navigator) {
  margin-top: 0;
}
@media (max-width: 1080px) {
  .count-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .overview-two-col {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 680px) {
  .count-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .session-panel,
  .quick-panel,
  .acceptance-panel {
    padding: 19px;
  }
  .session-list {
    grid-template-columns: 1fr;
  }
}
</style>
