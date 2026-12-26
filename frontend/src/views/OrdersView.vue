<template>
  <div class="orders-page">
    <div class="container">
      <PageHeader
        eyebrow="MY ORDERS"
        title="我的订单"
        description="从预约到完成，每一笔交易都有迹可循。卖家确认前可取消，完成后买家可以评价。"
      />

      <div class="orders-toolbar">
        <div class="side-switch" role="tablist" aria-label="订单方向">
          <button
            v-for="item in sideOptions"
            :key="item.value"
            type="button"
            role="tab"
            class="side-tab"
            :class="{ 'is-active': side === item.value }"
            :aria-selected="side === item.value"
            @click="changeSide(item.value)"
          >
            {{ item.label }}
          </button>
        </div>
        <div class="toolbar-right">
          <el-select v-model="status" clearable placeholder="全部状态" class="status-select" @change="changeStatus">
            <el-option v-for="item in ORDER_STATUS_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
          <el-button circle plain aria-label="刷新订单" @click="load">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <div v-if="loading" class="order-list" aria-label="正在加载订单">
        <div v-for="index in 3" :key="index" class="order-skeleton">
          <div class="skeleton-cover"></div>
          <div class="skeleton-body">
            <div class="skeleton-line skeleton-line--short"></div>
            <div class="skeleton-line skeleton-line--title"></div>
            <div class="skeleton-line skeleton-line--medium"></div>
          </div>
        </div>
      </div>

      <el-alert
        v-else-if="errorMessage"
        type="error"
        :closable="false"
        show-icon
        :title="errorMessage"
      >
        <template #default>
          <el-button class="retry-button" type="primary" plain size="small" @click="load">重新加载</el-button>
        </template>
      </el-alert>

      <template v-else-if="orders.length">
        <div class="order-list">
          <router-link
            v-for="order in orders"
            :key="order.order_id"
            :to="{ name: 'order-detail', params: { id: order.order_id } }"
            class="order-card"
          >
            <div class="order-cover">
              <BookCover :title="order.title" size="sm" />
            </div>
            <div class="order-main">
              <div class="order-topline">
                <span class="order-side">{{ sideLabel(order) }}</span>
                <span class="order-number">{{ order.order_no }}</span>
              </div>
              <h3>{{ order.title }}</h3>
              <p class="order-meta">
                <span>ISBN {{ order.isbn }}</span>
                <span>{{ order.campus }}</span>
                <span>{{ formatDateTime(order.created_at) }}</span>
              </p>
              <p v-if="order.status === 'RESERVED'" class="order-deadline">
                预约确认截止于 {{ formatDateTime(order.expires_at) }}
              </p>
            </div>
            <div class="order-side-column">
              <StatusPill :label="orderStatusLabel(order.status)" :tone="ORDER_STATUS_META[order.status]?.tone" />
              <strong class="order-amount">{{ formatMoney(order.amount) }}</strong>
              <span v-if="order.review_id" class="reviewed-mark">
                <el-icon><ChatDotRound /></el-icon>
                已评价
              </span>
              <span class="order-link">查看详情 <el-icon><ArrowRight /></el-icon></span>
            </div>
          </router-link>
        </div>
        <div v-if="total > pageSize" class="pagination-wrap">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="page"
            :page-size="pageSize"
            :total="total"
            @current-change="changePage"
          />
        </div>
      </template>

      <EmptyState
        v-else
        title="这个筛选条件下还没有订单"
        description="去首页找一本合适的教材，提交预约后就会出现在这里。"
      >
        <router-link class="empty-browse" to="/">去找教材</router-link>
        <el-button v-if="hasFilter" text @click="resetFilters">清除筛选</el-button>
      </EmptyState>

      <div class="orders-note">
        <el-icon><InfoFilled /></el-icon>
        <p>订单金额是预约时的售价快照。卖家确认后才能完成交易；买家可以在完成后的订单里留下一次评价。</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowRight,
  ChatDotRound,
  InfoFilled,
  Refresh,
} from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusPill from '@/components/StatusPill.vue'
import { orderApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuth } from '@/stores/auth'
import {
  ORDER_STATUS_META,
  ORDER_STATUS_OPTIONS,
  formatDateTime,
  formatMoney,
  orderStatusLabel,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const pageSize = 8
const sideOptions = [
  { value: 'all', label: '全部' },
  { value: 'buyer', label: '我买到的' },
  { value: 'seller', label: '我卖出的' },
]

const loading = ref(true)
const errorMessage = ref('')
const orders = ref([])
const total = ref(0)
const side = ref('all')
const status = ref(null)
const page = ref(1)

const hasFilter = computed(() => side.value !== 'all' || status.value !== null || page.value > 1)

function readQuery() {
  const query = route.query
  side.value = ['all', 'buyer', 'seller'].includes(query.side) ? query.side : 'all'
  const statusValue = typeof query.status === 'string' ? query.status : null
  status.value = ORDER_STATUS_OPTIONS.some((item) => item.value === statusValue) ? statusValue : null
  const currentPage = Number(query.page)
  page.value = Number.isInteger(currentPage) && currentPage > 1 ? currentPage : 1
}

function queryForState() {
  const query = {}
  if (side.value !== 'all') query.side = side.value
  if (status.value) query.status = status.value
  if (page.value > 1) query.page = String(page.value)
  return query
}

let ignoreRouteSync = false

function syncUrl() {
  ignoreRouteSync = true
  router
    .replace({ name: 'orders', query: queryForState() })
    .catch(() => {})
    .finally(async () => {
      await nextTick()
      ignoreRouteSync = false
    })
}

function sideLabel(order) {
  return order.buyer_id === auth.state.user?.user_id ? '我买入' : '我卖出'
}

async function load() {
  loading.value = true
  errorMessage.value = ''
  try {
    const data = await orderApi.list({
      side: side.value,
      status: status.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    orders.value = data.items || []
    total.value = data.total || 0
    if (!orders.value.length && total.value > 0 && page.value > 1) {
      page.value = 1
      syncUrl()
      await load()
    }
  } catch (error) {
    orders.value = []
    total.value = 0
    errorMessage.value = getErrorMessage(error, '订单加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function changeSide(nextSide) {
  if (nextSide === side.value) return
  side.value = nextSide
  page.value = 1
  syncUrl()
  await load()
}

async function changeStatus() {
  page.value = 1
  syncUrl()
  await load()
}

async function changePage(nextPage) {
  page.value = nextPage
  syncUrl()
  await load()
}

async function resetFilters() {
  side.value = 'all'
  status.value = null
  page.value = 1
  syncUrl()
  await load()
}

onMounted(async () => {
  readQuery()
  await load()
})

// A header link such as 我的订单 navigates to /orders without a query; reset the
// visible filters in that case. Filter clicks use syncUrl() and are ignored here.
watch(
  () => route.query,
  () => {
    if (ignoreRouteSync) return
    readQuery()
    load()
  },
)
</script>

<style scoped>
.orders-page {
  padding: 44px 0 78px;
}
.orders-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 22px;
}
.side-switch {
  display: inline-flex;
  padding: 4px;
  background: rgba(255, 253, 248, 0.68);
  border: 1px solid var(--bc-border);
  border-radius: 999px;
}
.side-tab {
  padding: 8px 16px;
  color: var(--bc-muted);
  font: inherit;
  font-size: 13px;
  font-weight: 600;
  background: transparent;
  border: 0;
  border-radius: 999px;
  cursor: pointer;
  transition: background 0.2s ease, color 0.2s ease;
}
.side-tab:hover {
  color: var(--bc-primary);
}
.side-tab.is-active {
  color: #fff8ec;
  background: var(--bc-primary);
  box-shadow: 0 7px 15px rgba(31, 111, 92, 0.18);
}
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 9px;
}
.status-select {
  width: 160px;
}
.order-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.order-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 15px 20px 15px 15px;
  color: inherit;
  background: rgba(255, 253, 248, 0.86);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: 0 8px 22px rgba(31, 42, 36, 0.035);
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}
.order-card:hover {
  transform: translateY(-2px);
  border-color: rgba(31, 111, 92, 0.22);
  box-shadow: 0 15px 32px rgba(31, 42, 36, 0.08);
}
.order-cover {
  flex: none;
  width: 80px;
}
.order-main {
  flex: 1;
  min-width: 0;
}
.order-topline {
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--bc-muted);
  font-size: 11px;
}
.order-side {
  padding: 3px 7px;
  color: var(--bc-primary-deep);
  font-weight: 700;
  background: var(--bc-primary-soft);
  border-radius: 5px;
}
.order-number {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.order-main h3 {
  margin: 6px 0 0;
  overflow: hidden;
  font-size: 20px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.order-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  margin: 8px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
}
.order-deadline {
  margin: 7px 0 0;
  color: #976611;
  font-size: 11px;
}
.order-side-column {
  display: flex;
  flex: none;
  flex-direction: column;
  align-items: flex-end;
  gap: 7px;
  min-width: 120px;
}
.order-amount {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 24px;
  line-height: 1.2;
}
.reviewed-mark {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--bc-primary);
  font-size: 11px;
}
.order-link {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
}
.order-skeleton {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 15px;
  background: rgba(255, 253, 248, 0.62);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
}
.skeleton-cover {
  flex: none;
  width: 80px;
  aspect-ratio: 3 / 4;
  border-radius: 9px;
  background: linear-gradient(110deg, #e6e1d7 25%, #f4f0e7 38%, #e6e1d7 55%);
  background-size: 300% 100%;
  animation: order-shine 1.5s ease infinite;
}
.skeleton-body {
  flex: 1;
}
.skeleton-line {
  height: 12px;
  margin-bottom: 11px;
  background: #e8e3d9;
  border-radius: 6px;
  animation: order-shine 1.5s ease infinite;
}
.skeleton-line--short {
  width: 22%;
  height: 9px;
}
.skeleton-line--title {
  width: 58%;
  height: 22px;
}
.skeleton-line--medium {
  width: 38%;
}
@keyframes order-shine {
  to {
    background-position: -300% 0;
  }
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 30px;
}
.empty-browse {
  display: inline-flex;
  padding: 10px 17px;
  color: #fff8ec;
  font-size: 13px;
  font-weight: 700;
  background: var(--bc-primary);
  border-radius: 999px;
}
.orders-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 17px 0 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  line-height: 1.8;
}
.orders-note .el-icon {
  flex: none;
  margin-top: 3px;
}
.orders-note p {
  margin: 0;
}
.retry-button {
  margin-top: 8px;
}
@media (max-width: 720px) {
  .orders-page {
    padding-top: 30px;
  }
  .orders-toolbar {
    align-items: stretch;
    flex-direction: column;
  }
  .side-switch {
    align-self: flex-start;
  }
  .toolbar-right {
    justify-content: space-between;
  }
  .status-select {
    flex: 1;
  }
  .order-card {
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 14px;
    padding: 13px;
  }
  .order-main {
    flex-basis: calc(100% - 95px);
  }
  .order-side-column {
    flex-basis: 100%;
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    padding-top: 12px;
    border-top: 1px solid var(--bc-border);
  }
  .order-link {
    margin-left: auto;
  }
  .order-amount {
    order: -1;
  }
}
</style>
