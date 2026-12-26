<template>
  <div class="events-tab">
    <div class="events-toolbar">
      <div class="mode-switch" role="tablist" aria-label="事件与审计视图">
        <button
          type="button"
          role="tab"
          class="mode-tab"
          :class="{ 'is-active': mode === 'events' }"
          :aria-selected="mode === 'events'"
          @click="mode = 'events'"
        >
          <el-icon><Clock /></el-icon>
          订单事件
          <span>{{ eventTotal }}</span>
        </button>
        <button
          type="button"
          role="tab"
          class="mode-tab"
          :class="{ 'is-active': mode === 'audit' }"
          :aria-selected="mode === 'audit'"
          @click="mode = 'audit'"
        >
          <el-icon><DocumentChecked /></el-icon>
          改价与导入审计
          <span>{{ auditTotal }}</span>
        </button>
      </div>
      <el-button :loading="mode === 'events' ? eventLoading : auditLoading" plain @click="refreshCurrent">
        <el-icon><Refresh /></el-icon>
        刷新当前列表
      </el-button>
    </div>

    <section v-if="mode === 'events'" class="panel event-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">S16 · ORDER_EVENT</p>
          <h2>订单事件时间线</h2>
        </div>
        <span class="source-pill"><el-icon><Bell /></el-icon>TRIGGER WRITES</span>
      </div>
      <p class="panel-desc">
        每笔订单的创建、确认、完成、取消和超时都由触发器写入事件；这里支持按订单 ID 过滤，并按事件 ID 倒序分页。
      </p>
      <form class="filter-bar" @submit.prevent="searchEvents">
        <el-input
          v-model="eventFilter"
          class="id-filter"
          clearable
          placeholder="订单 ID"
          aria-label="按订单 ID 过滤事件"
          inputmode="numeric"
        />
        <el-button type="primary" plain native-type="submit">查询事件</el-button>
        <span class="filter-hint">留空查看全部</span>
      </form>

      <div v-if="eventError" class="inline-error">
        <span>{{ eventError }}</span>
        <el-button text type="primary" size="small" @click="loadEvents">重试</el-button>
      </div>
      <div v-else class="table-scroll" v-loading="eventLoading">
        <table class="event-table">
          <thead>
            <tr>
              <th>事件</th>
              <th>订单</th>
              <th>状态变化</th>
              <th>操作者</th>
              <th>原因</th>
              <th>发生时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="event in eventRows" :key="event.event_id">
              <td><span class="row-id">#{{ event.event_id }}</span></td>
              <td><span class="row-id">#{{ event.order_id }}</span></td>
              <td>
                <div class="status-change">
                  <span>{{ event.old_status ? orderStatusLabel(event.old_status) : '创建' }}</span>
                  <el-icon><ArrowRight /></el-icon>
                  <span class="new-status">{{ orderStatusLabel(event.new_status) }}</span>
                </div>
              </td>
              <td>{{ event.operator_id ? `用户 #${event.operator_id}` : '系统' }}</td>
              <td class="reason-cell">{{ event.reason || '—' }}</td>
              <td class="time-cell">{{ formatDateTime(event.event_time) }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!eventLoading && !eventRows.length" class="table-empty">
          {{ eventFilter ? '这个订单没有事件记录。' : '还没有订单事件。' }}
        </p>
      </div>
      <div v-if="eventTotal > eventPageSize" class="pagination-wrap">
        <el-pagination
          background
          layout="prev, pager, next"
          :current-page="eventPage"
          :page-size="eventPageSize"
          :total="eventTotal"
          @current-change="changeEventPage"
        />
      </div>
    </section>

    <section v-else class="panel event-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">AUDIT · OPERATION_AUDIT</p>
          <h2>改价与 CSV 导入审计</h2>
        </div>
        <span class="source-pill"><el-icon><DocumentChecked /></el-icon>AUDIT LOG</span>
      </div>
      <p class="panel-desc">
        只读展示改价和 CSV 导入的审计记录。改价明细记录旧价和新价；导入记录记录新增和跳过的行数，便于追查数据来源。
      </p>
      <form class="filter-bar" @submit.prevent="searchAudits">
        <el-input
          v-model="auditFilter"
          class="id-filter"
          clearable
          placeholder="挂牌 ID"
          aria-label="按挂牌 ID 过滤审计"
          inputmode="numeric"
        />
        <el-button type="primary" plain native-type="submit">查询审计</el-button>
        <span class="filter-hint">留空查看全部</span>
      </form>

      <div v-if="auditError" class="inline-error">
        <span>{{ auditError }}</span>
        <el-button text type="primary" size="small" @click="loadAudits">重试</el-button>
      </div>
      <div v-else class="table-scroll" v-loading="auditLoading">
        <table class="event-table audit-table">
          <thead>
            <tr>
              <th>审计</th>
              <th>动作</th>
              <th>对象</th>
              <th>操作者</th>
              <th>详情</th>
              <th>时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="audit in auditRows" :key="audit.audit_id">
              <td><span class="row-id">#{{ audit.audit_id }}</span></td>
              <td><span class="action-tag" :class="audit.action === 'PRICE_CHANGE' ? 'is-price' : 'is-import'">{{ actionLabel(audit.action) }}</span></td>
              <td>{{ audit.object_type }} <span class="row-id">#{{ audit.object_id ?? '—' }}</span></td>
              <td>{{ audit.user_id ? `用户 #${audit.user_id}` : '系统' }}</td>
              <td class="detail-cell">{{ auditDetail(audit) }}</td>
              <td class="time-cell">{{ formatDateTime(audit.created_at) }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="!auditLoading && !auditRows.length" class="table-empty">
          {{ auditFilter ? '这个挂牌没有改价或导入审计记录。' : '还没有审计记录。' }}
        </p>
      </div>
      <div v-if="auditTotal > auditPageSize" class="pagination-wrap">
        <el-pagination
          background
          layout="prev, pager, next"
          :current-page="auditPage"
          :page-size="auditPageSize"
          :total="auditTotal"
          @current-change="changeAuditPage"
        />
      </div>
    </section>

    <div class="events-note">
      <el-icon><InfoFilled /></el-icon>
      <p>
        事件和审计均来自实际数据库记录。审计详情中的历史价格使用两位小数显示；页面不展示任何人工编辑或删除审计的操作。
      </p>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import {
  ArrowRight,
  Bell,
  Clock,
  DocumentChecked,
  InfoFilled,
  Refresh,
} from '@element-plus/icons-vue'
import { adminApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { formatDateTime, formatMoney, orderStatusLabel } from '@/utils/format'

const mode = ref('events')
const pageSize = 12

const eventRows = ref([])
const eventTotal = ref(0)
const eventPage = ref(1)
const eventFilter = ref('')
const eventLoading = ref(true)
const eventError = ref('')

const auditRows = ref([])
const auditTotal = ref(0)
const auditPage = ref(1)
const auditFilter = ref('')
const auditLoading = ref(true)
const auditError = ref('')

function parseOptionalId(value) {
  const text = String(value || '').trim()
  if (!text) return { ok: true, value: undefined }
  if (!/^\d+$/.test(text) || Number(text) < 1) {
    return { ok: false, message: 'ID 必须是正整数' }
  }
  return { ok: true, value: Number(text) }
}

async function loadEvents() {
  eventLoading.value = true
  eventError.value = ''
  const parsed = parseOptionalId(eventFilter.value)
  if (!parsed.ok) {
    eventLoading.value = false
    eventError.value = parsed.message
    return
  }
  try {
    const data = await adminApi.events({
      order_id: parsed.value,
      page: eventPage.value,
      page_size: pageSize,
    })
    eventRows.value = data.items || []
    eventTotal.value = data.total || 0
    if (!eventRows.value.length && eventTotal.value > 0 && eventPage.value > 1) {
      eventPage.value = 1
      await loadEvents()
    }
  } catch (error) {
    eventRows.value = []
    eventTotal.value = 0
    eventError.value = getErrorMessage(error, '订单事件加载失败')
  } finally {
    eventLoading.value = false
  }
}

async function loadAudits() {
  auditLoading.value = true
  auditError.value = ''
  const parsed = parseOptionalId(auditFilter.value)
  if (!parsed.ok) {
    auditLoading.value = false
    auditError.value = parsed.message
    return
  }
  try {
    const data = await adminApi.audit({
      listing_id: parsed.value,
      page: auditPage.value,
      page_size: pageSize,
    })
    auditRows.value = data.items || []
    auditTotal.value = data.total || 0
    if (!auditRows.value.length && auditTotal.value > 0 && auditPage.value > 1) {
      auditPage.value = 1
      await loadAudits()
    }
  } catch (error) {
    auditRows.value = []
    auditTotal.value = 0
    auditError.value = getErrorMessage(error, '审计记录加载失败')
  } finally {
    auditLoading.value = false
  }
}

async function searchEvents() {
  eventPage.value = 1
  await loadEvents()
}

async function searchAudits() {
  auditPage.value = 1
  await loadAudits()
}

async function changeEventPage(page) {
  eventPage.value = page
  await loadEvents()
}

async function changeAuditPage(page) {
  auditPage.value = page
  await loadAudits()
}

async function refreshCurrent() {
  if (mode.value === 'events') await loadEvents()
  else await loadAudits()
}

function actionLabel(action) {
  if (action === 'PRICE_CHANGE') return '改价'
  if (action === 'IMPORT_CSV') return 'CSV 导入'
  return action
}

function auditDetail(audit) {
  let detail = audit.detail_json
  if (typeof detail === 'string') {
    try {
      detail = JSON.parse(detail)
    } catch {
      return detail
    }
  }
  if (!detail || typeof detail !== 'object') return '—'
  if (audit.action === 'PRICE_CHANGE') {
    const oldPrice = detail.old_price ?? detail.oldPrice
    const newPrice = detail.new_price ?? detail.newPrice
    if (oldPrice !== undefined && newPrice !== undefined) {
      return `${formatMoney(oldPrice)} → ${formatMoney(newPrice)}`
    }
  }
  if (audit.action === 'IMPORT_CSV') {
    return `新增 ${detail.inserted ?? '—'} 条 · 跳过 ${detail.skipped ?? '—'} 条`
  }
  const entries = Object.entries(detail)
  if (!entries.length) return '—'
  return entries.map(([key, value]) => `${key}: ${value}`).join(' · ')
}

onMounted(async () => {
  await Promise.allSettled([loadEvents(), loadAudits()])
})
</script>

<style scoped>
.events-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 17px;
}
.mode-switch {
  display: inline-flex;
  padding: 4px;
  background: rgba(255, 253, 248, 0.68);
  border: 1px solid var(--bc-border);
  border-radius: 999px;
}
.mode-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 15px;
  color: var(--bc-muted);
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  background: transparent;
  border: 0;
  border-radius: 999px;
  cursor: pointer;
  transition: color 0.2s ease, background 0.2s ease;
}
.mode-tab:hover {
  color: var(--bc-primary);
}
.mode-tab.is-active {
  color: #fff8ec;
  background: var(--bc-primary);
}
.mode-tab > span {
  display: inline-grid;
  place-items: center;
  min-width: 19px;
  height: 18px;
  padding: 0 5px;
  color: var(--bc-primary);
  font-family: Consolas, monospace;
  font-size: 9px;
  background: var(--bc-primary-soft);
  border-radius: 999px;
}
.mode-tab.is-active > span {
  color: var(--bc-primary-deep);
  background: #f1ddbb;
}
.event-panel {
  padding: 23px 25px 16px;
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
  margin: 0 0 16px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.filter-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}
.id-filter {
  width: 160px;
}
.filter-hint {
  color: var(--bc-muted-light);
  font-size: 10.5px;
}
.table-scroll {
  overflow-x: auto;
  margin: 0 -8px;
}
.event-table {
  width: 100%;
  min-width: 760px;
  border-collapse: collapse;
  text-align: left;
}
.event-table.audit-table {
  min-width: 800px;
}
.event-table th {
  padding: 10px 8px;
  color: var(--bc-muted);
  font-size: 10.5px;
  font-weight: 700;
  border-bottom: 1px solid var(--bc-border);
  white-space: nowrap;
}
.event-table td {
  padding: 11px 8px;
  color: var(--bc-ink-soft);
  font-size: 11.5px;
  border-bottom: 1px solid rgba(31, 42, 36, 0.065);
  vertical-align: middle;
}
.event-table tbody tr:last-child td {
  border-bottom: 0;
}
.event-table tbody tr:hover {
  background: rgba(31, 111, 92, 0.025);
}
.row-id {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10.5px;
}
.status-change {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--bc-muted);
  font-size: 10.5px;
  white-space: nowrap;
}
.status-change .el-icon {
  color: var(--bc-accent);
  font-size: 11px;
}
.new-status {
  color: var(--bc-ink-soft);
  font-weight: 700;
}
.reason-cell,
.detail-cell {
  max-width: 240px;
  color: var(--bc-muted);
  font-size: 10.5px;
  line-height: 1.55;
}
.time-cell {
  color: var(--bc-muted-light);
  font-size: 10px;
  white-space: nowrap;
}
.action-tag {
  display: inline-block;
  padding: 3px 6px;
  font-size: 9px;
  font-weight: 700;
  border-radius: 5px;
  white-space: nowrap;
}
.action-tag.is-price {
  color: #8a5b15;
  background: var(--bc-accent-soft);
}
.action-tag.is-import {
  color: var(--bc-primary);
  background: var(--bc-primary-soft);
}
.table-empty {
  padding: 30px 0 7px;
  margin: 0;
  color: var(--bc-muted);
  font-size: 12px;
  text-align: center;
}
.inline-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 13px;
  color: var(--bc-danger);
  font-size: 11.5px;
  background: #faecea;
  border-radius: 10px;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 16px;
}
.events-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 16px 2px 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.events-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.events-note p {
  margin: 0;
}
@media (max-width: 760px) {
  .events-toolbar {
    align-items: stretch;
    flex-direction: column;
  }
  .mode-switch {
    align-self: flex-start;
    max-width: 100%;
    overflow-x: auto;
  }
  .mode-tab {
    white-space: nowrap;
  }
  .event-panel {
    padding: 19px;
  }
  .panel-heading {
    flex-direction: column;
  }
  .id-filter {
    flex: 1;
  }
}
</style>
