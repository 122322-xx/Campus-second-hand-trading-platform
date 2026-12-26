<template>
  <div class="order-detail-page">
    <div class="container">
      <router-link class="back-link" :to="{ name: 'orders' }">
        <el-icon><ArrowLeft /></el-icon>
        返回我的订单
      </router-link>

      <div v-if="loading" class="order-detail-loading">
        <div class="skeleton-line skeleton-line--short"></div>
        <div class="skeleton-line skeleton-line--title"></div>
        <div class="skeleton-block"></div>
      </div>

      <EmptyState
        v-else-if="errorMessage"
        title="这笔订单暂时看不到"
        :description="errorMessage"
      >
        <el-button type="primary" native-type="button" @click="load">重新加载</el-button>
        <router-link class="empty-back" to="/orders">回到我的订单</router-link>
      </EmptyState>

      <template v-else-if="order">
        <header class="order-hero">
          <div class="order-hero-cover">
            <BookCover :title="order.title" size="sm" />
          </div>
          <div class="order-hero-copy">
            <p class="eyebrow">ORDER DETAIL</p>
            <h1>{{ order.title }}</h1>
            <p class="order-hero-meta">
              <span>订单号 {{ order.order_no }}</span>
              <span>ISBN {{ order.isbn }}</span>
              <span>{{ order.campus }}</span>
            </p>
          </div>
          <div class="order-hero-status">
            <span class="side-badge">{{ sideLabel }}</span>
            <StatusPill :label="orderStatusLabel(order.status)" :tone="ORDER_STATUS_META[order.status]?.tone" />
            <strong>{{ formatMoney(order.amount) }}</strong>
          </div>
        </header>

        <div class="order-detail-grid">
          <div class="order-main-column">
            <section class="panel order-state-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">STATUS</p>
                  <h2>交易进度</h2>
                </div>
                <span class="status-hint">{{ statusHint }}</span>
              </div>
              <div class="order-event-list">
                <div v-for="(event, index) in order.events" :key="event.event_id" class="order-event">
                  <span class="event-index">{{ String(index + 1).padStart(2, '0') }}</span>
                  <div class="event-copy">
                    <strong>{{ eventTitle(event) }}</strong>
                    <p>
                      {{ formatDateTime(event.event_time) }}
                      <span>·</span>
                      {{ event.operator_id ? `操作者 #${event.operator_id}` : '系统' }}
                    </p>
                    <small v-if="event.reason">{{ event.reason }}</small>
                  </div>
                </div>
              </div>
            </section>

            <section v-if="order.status === 'COMPLETED'" class="panel review-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">REVIEW</p>
                  <h2>买家评价</h2>
                </div>
                <span v-if="order.review" class="review-done">
                  <el-icon><CircleCheck /></el-icon>
                  已完成
                </span>
              </div>

              <div v-if="order.review" class="review-view">
                <div class="review-rating">
                  <el-rate :model-value="order.review.rating" disabled />
                  <strong>{{ order.review.rating }}.0</strong>
                </div>
                <p class="review-content">{{ order.review.content || '买家没有留下文字评价。' }}</p>
                <small>{{ formatDateTime(order.review.created_at) }}</small>
              </div>

              <form v-else-if="isBuyer" class="review-form" @submit.prevent="submitReview">
                <p class="review-prompt">教材已经交接完成，给这次交易留一句真实的评价吧。</p>
                <div class="review-field">
                  <label>评分</label>
                  <el-rate v-model="reviewForm.rating" :max="5" show-text :texts="ratingTexts" />
                </div>
                <div class="review-field">
                  <label for="review-content">评价内容（可选）</label>
                  <el-input
                    id="review-content"
                    v-model="reviewForm.content"
                    type="textarea"
                    :rows="3"
                    maxlength="1000"
                    show-word-limit
                    placeholder="教材成色、沟通和交接体验如何？"
                  />
                </div>
                <el-button type="primary" native-type="submit" :loading="reviewSubmitting">提交评价</el-button>
              </form>

              <p v-else class="review-waiting">订单已完成，等待买家评价。</p>
            </section>

            <section class="panel order-info-panel">
              <div class="panel-heading">
                <div>
                  <p class="eyebrow">DETAILS</p>
                  <h2>订单信息</h2>
                </div>
              </div>
              <dl class="info-list">
                <div>
                  <dt>成交金额</dt>
                  <dd>{{ formatMoney(order.amount) }}</dd>
                </div>
                <div>
                  <dt>下单时间</dt>
                  <dd>{{ formatDateTime(order.created_at) }}</dd>
                </div>
                <div>
                  <dt>确认截止</dt>
                  <dd>{{ formatDateTime(order.expires_at) }}</dd>
                </div>
                <div>
                  <dt>买家</dt>
                  <dd>用户 #{{ order.buyer_id }} {{ isBuyer ? '（我）' : '' }}</dd>
                </div>
                <div>
                  <dt>卖家</dt>
                  <dd>用户 #{{ order.seller_id }} {{ isSeller ? '（我）' : '' }}</dd>
                </div>
                <div>
                  <dt>当前版本</dt>
                  <dd>#{{ order.version }}</dd>
                </div>
              </dl>
              <p class="snapshot-note">订单金额是预约时挂牌售价的快照，后续改价不会影响这笔订单。</p>
            </section>
          </div>

          <aside class="order-side-column">
            <section class="panel action-panel">
              <p class="eyebrow">NEXT STEP</p>
              <h2>{{ actionTitle }}</h2>
              <p class="action-desc">{{ actionDescription }}</p>
              <div class="action-buttons">
                <el-button
                  v-if="canConfirm"
                  type="primary"
                  size="large"
                  :loading="actionLoading === 'CONFIRM'"
                  @click="transition('CONFIRM')"
                >
                  确认预约
                </el-button>
                <el-button
                  v-if="canComplete"
                  type="primary"
                  size="large"
                  :loading="actionLoading === 'COMPLETE'"
                  @click="transition('COMPLETE')"
                >
                  完成交易
                </el-button>
                <el-button
                  v-if="canCancel"
                  size="large"
                  :loading="actionLoading === 'CANCEL'"
                  @click="transition('CANCEL')"
                >
                  取消预约
                </el-button>
                <button
                  v-if="order.status === 'COMPLETED' && isBuyer && !order.review"
                  type="button"
                  class="action-link"
                  @click="scrollToReview"
                >
                  去评价
                </button>
              </div>
              <router-link class="listing-link" :to="{ name: 'listing-detail', params: { id: order.listing_id } }">
                查看教材详情
                <el-icon><ArrowRight /></el-icon>
              </router-link>
            </section>

            <section class="panel side-note">
              <el-icon><InfoFilled /></el-icon>
              <p>
                线上预约后由卖家确认，双方线下见面完成交易。若暂时无法继续，订单双方都可以在完成前取消预约。
              </p>
            </section>
          </aside>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  ArrowRight,
  CircleCheck,
  InfoFilled,
} from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import EmptyState from '@/components/EmptyState.vue'
import StatusPill from '@/components/StatusPill.vue'
import { orderApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuth } from '@/stores/auth'
import {
  ORDER_STATUS_META,
  formatDateTime,
  formatMoney,
  orderStatusLabel,
} from '@/utils/format'

const props = defineProps({
  id: { type: String, required: true },
})

const auth = useAuth()

const order = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const actionLoading = ref('')
const reviewSubmitting = ref(false)
const reviewForm = reactive({ rating: 5, content: '' })
const ratingTexts = ['很不满意', '不太满意', '一般', '满意', '非常满意']

const orderId = computed(() => Number(props.id))
const isBuyer = computed(() => order.value?.buyer_id === auth.state.user?.user_id)
const isSeller = computed(() => order.value?.seller_id === auth.state.user?.user_id)
const sideLabel = computed(() => (isBuyer.value ? '我买入' : '我卖出'))

const canConfirm = computed(() => isSeller.value && order.value?.status === 'RESERVED')
const canComplete = computed(() => isSeller.value && order.value?.status === 'CONFIRMED')
const canCancel = computed(
  () => (isBuyer.value || isSeller.value) && ['RESERVED', 'CONFIRMED'].includes(order.value?.status),
)

const statusHint = computed(() => {
  const status = order.value?.status
  if (status === 'RESERVED') return '等待卖家确认预约'
  if (status === 'CONFIRMED') return '约定时间，线下见面完成交易'
  if (status === 'COMPLETED') return '交易已完成'
  if (status === 'CANCELLED') return '订单已取消，挂牌已释放'
  if (status === 'EXPIRED') return '预约超时，挂牌已释放'
  return ''
})

const actionTitle = computed(() => {
  if (order.value?.status === 'RESERVED') return isSeller.value ? '确认这次预约' : '等待卖家确认'
  if (order.value?.status === 'CONFIRMED') return isSeller.value ? '完成这次交易' : '准备线下见面'
  if (order.value?.status === 'COMPLETED') return isBuyer.value && !order.value.review ? '留下评价' : '交易已完成'
  return '订单已结束'
})

const actionDescription = computed(() => {
  if (order.value?.status === 'RESERVED') {
    return isSeller.value
      ? '确认后会通知买家，双方按约定时间线下见面。请确认教材和价格无误。'
      : '卖家确认后订单进入「待线下完成」。如果卖家未及时确认，预约到期后将自动释放。'
  }
  if (order.value?.status === 'CONFIRMED') {
    return isSeller.value
      ? '线下交接完成后点击「完成交易」，之后买家可以评价。'
      : '记得和卖家确认见面时间和地点。交易完成后由卖家标记完成。'
  }
  if (order.value?.status === 'COMPLETED') {
    return isBuyer.value && !order.value.review
      ? '已经完成交易，你的评价会帮助下一位同学了解这位卖家和这本教材。'
      : '这笔订单已经完成，历史记录会保留在书循环里。'
  }
  if (order.value?.status === 'CANCELLED') {
    return '这次预约已经取消，封面和价格不会再占用。你可以重新找一本教材。'
  }
  if (order.value?.status === 'EXPIRED') {
    return '预约超过确认时间，系统已自动释放挂牌。需要的话可以重新预约。'
  }
  return ''
})

function eventTitle(event) {
  if (!event.old_status) return `进入「${orderStatusLabel(event.new_status)}」`
  return `${orderStatusLabel(event.old_status)} → ${orderStatusLabel(event.new_status)}`
}

async function load() {
  loading.value = true
  errorMessage.value = ''
  try {
    order.value = await orderApi.detail(orderId.value)
  } catch (error) {
    order.value = null
    errorMessage.value = getErrorMessage(error, '订单详情加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function transition(action) {
  if (actionLoading.value) return
  const copy = {
    CONFIRM: { title: '确认预约', text: '确认后买家会看到订单已确认，请按约定完成线下见面。', confirm: '确认预约' },
    COMPLETE: { title: '完成交易', text: '确认已在现实中完成教材和金额的交接？完成后买家可以评价。', confirm: '完成交易' },
    CANCEL: { title: '取消预约', text: '取消后这本教材会重新回到可预约状态，确定取消吗？', confirm: '取消预约' },
  }[action]
  try {
    await ElMessageBox.confirm(copy.text, copy.title, {
      confirmButtonText: copy.confirm,
      cancelButtonText: '我再想想',
      type: action === 'CANCEL' ? 'warning' : 'info',
    })
  } catch {
    return
  }
  actionLoading.value = action
  try {
    await orderApi.transition(orderId.value, action)
    ElMessage.success(
      action === 'CONFIRM' ? '已确认预约' : action === 'COMPLETE' ? '交易已完成' : '预约已取消',
    )
    await load()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '操作失败，请稍后重试'))
    if (['RESERVATION_EXPIRED', 'ORDER_STATE_CONFLICT', 'INVALID_ORDER_TRANSITION'].includes(error.code)) {
      await load()
    }
  } finally {
    actionLoading.value = ''
  }
}

async function submitReview() {
  if (reviewSubmitting.value) return
  reviewSubmitting.value = true
  try {
    await orderApi.review(orderId.value, {
      rating: Number(reviewForm.rating),
      content: reviewForm.content.trim() || null,
    })
    ElMessage.success('评价已提交')
    await load()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '评价提交失败，请稍后重试'))
    if (error.code === 'REVIEW_REQUIRES_COMPLETED_ORDER') await load()
  } finally {
    reviewSubmitting.value = false
  }
}

function scrollToReview() {
  document.querySelector('.review-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

watch(
  () => props.id,
  () => {
    load()
  },
  { immediate: true },
)
</script>

<style scoped>
.order-detail-page {
  padding: 26px 0 78px;
}
.back-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 22px;
  color: var(--bc-muted);
  font-size: 13px;
  font-weight: 600;
}
.back-link:hover {
  color: var(--bc-primary);
}
.order-hero {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 20px 24px;
  margin-bottom: 24px;
  background: linear-gradient(100deg, rgba(255, 253, 248, 0.9), rgba(246, 234, 213, 0.66));
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
}
.order-hero-cover {
  flex: none;
  width: 76px;
}
.order-hero-copy {
  flex: 1;
  min-width: 0;
}
.order-hero-copy .eyebrow {
  margin-bottom: 5px;
}
.order-hero-copy h1 {
  margin: 0;
  overflow: hidden;
  font-size: clamp(23px, 3.1vw, 34px);
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.order-hero-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px 15px;
  margin: 9px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
}
.order-hero-status {
  display: flex;
  flex: none;
  flex-direction: column;
  align-items: flex-end;
  gap: 7px;
}
.side-badge {
  padding: 3px 7px;
  color: var(--bc-primary-deep);
  font-size: 10px;
  font-weight: 700;
  background: var(--bc-primary-soft);
  border-radius: 5px;
}
.order-hero-status strong {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 28px;
  line-height: 1.1;
}
.order-detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(280px, 0.4fr);
  align-items: start;
  gap: 24px;
}
.order-main-column {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.order-state-panel,
.review-panel,
.order-info-panel {
  padding: 24px 26px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 20px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 22px;
}
.status-hint {
  padding-top: 16px;
  color: var(--bc-muted);
  font-size: 11px;
  text-align: right;
}
.order-event-list {
  display: flex;
  flex-direction: column;
}
.order-event {
  display: flex;
  gap: 15px;
  position: relative;
  padding-bottom: 20px;
}
.order-event:last-child {
  padding-bottom: 0;
}
.order-event::before {
  content: '';
  position: absolute;
  top: 19px;
  bottom: 0;
  left: 11px;
  width: 1px;
  background: rgba(31, 111, 92, 0.2);
}
.order-event:last-child::before {
  display: none;
}
.event-index {
  position: relative;
  z-index: 1;
  display: grid;
  flex: none;
  place-items: center;
  width: 24px;
  height: 24px;
  color: var(--bc-primary);
  font-family: Georgia, serif;
  font-size: 10px;
  background: var(--bc-primary-soft);
  border: 1px solid rgba(31, 111, 92, 0.12);
  border-radius: 50%;
}
.event-copy strong {
  display: block;
  font-size: 13px;
}
.event-copy p {
  margin: 3px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
}
.event-copy p span {
  color: var(--bc-muted-light);
}
.event-copy small {
  display: block;
  margin-top: 3px;
  color: var(--bc-muted-light);
  font-size: 11px;
}
.review-panel .panel-heading {
  margin-bottom: 16px;
}
.review-done {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
}
.review-view {
  padding: 16px;
  background: rgba(230, 241, 236, 0.48);
  border-radius: 13px;
}
.review-rating {
  display: flex;
  align-items: center;
  gap: 10px;
}
.review-rating strong {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 18px;
}
.review-content {
  margin: 12px 0 0;
  color: var(--bc-ink-soft);
  font-size: 14px;
  line-height: 1.8;
}
.review-view small {
  display: block;
  margin-top: 9px;
  color: var(--bc-muted-light);
  font-size: 10px;
}
.review-prompt {
  margin: 0 0 17px;
  color: var(--bc-muted);
  font-size: 13px;
}
.review-field {
  display: flex;
  flex-direction: column;
  gap: 7px;
  margin-bottom: 17px;
}
.review-field > label {
  color: var(--bc-ink-soft);
  font-size: 12px;
  font-weight: 700;
}
.review-waiting {
  margin: 0;
  color: var(--bc-muted);
  font-size: 13px;
}
.info-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px 26px;
  margin: 0;
}
.info-list div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.info-list dt {
  color: var(--bc-muted-light);
  font-size: 11px;
}
.info-list dd {
  margin: 0;
  color: var(--bc-ink-soft);
  font-size: 13px;
  font-weight: 600;
}
.snapshot-note {
  margin: 22px 0 0;
  padding-top: 15px;
  color: var(--bc-muted-light);
  font-size: 11px;
  line-height: 1.7;
  border-top: 1px solid var(--bc-border);
}
.order-side-column {
  position: sticky;
  top: 100px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.action-panel {
  padding: 24px;
}
.action-panel .eyebrow {
  margin-bottom: 5px;
}
.action-panel h2 {
  margin: 0;
  font-size: 22px;
}
.action-desc {
  margin: 12px 0 20px;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.8;
}
.action-buttons {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 9px;
}
.action-buttons .el-button {
  width: 100%;
  margin-left: 0;
}
.action-link {
  padding: 4px 0 0;
  color: var(--bc-primary);
  font-family: inherit;
  font-size: 12px;
  font-weight: 700;
  text-align: center;
  background: transparent;
  border: 0;
  cursor: pointer;
}
.listing-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 20px;
  margin-top: 20px;
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
  border-top: 1px solid var(--bc-border);
}
.side-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 16px 18px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.8;
}
.side-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.side-note p {
  margin: 0;
}
.order-detail-loading {
  padding: 30px 0;
}
.skeleton-line {
  height: 16px;
  margin-bottom: 17px;
  background: #e8e3d9;
  border-radius: 6px;
  animation: detail-load 1.5s ease infinite;
}
.skeleton-line--short {
  width: 18%;
  height: 10px;
}
.skeleton-line--title {
  width: 55%;
  height: 36px;
}
.skeleton-block {
  height: 250px;
  margin-top: 22px;
  background: #ece7dd;
  border-radius: 18px;
  animation: detail-load 1.5s ease infinite;
}
@keyframes detail-load {
  50% {
    opacity: 0.55;
  }
}
.empty-back {
  margin-left: 15px;
  color: var(--bc-primary);
  font-size: 13px;
  font-weight: 700;
}
@media (max-width: 900px) {
  .order-detail-grid {
    grid-template-columns: 1fr;
  }
  .order-side-column {
    position: static;
    order: -1;
  }
  .action-panel {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 0 20px;
  }
  .action-panel > .eyebrow,
  .action-panel > h2,
  .action-panel > .action-desc {
    grid-column: 1 / -1;
  }
  .action-panel > .action-desc {
    margin-bottom: 14px;
  }
  .action-buttons {
    flex-direction: row;
    flex-wrap: wrap;
  }
  .action-buttons .el-button {
    width: auto;
  }
  .listing-link {
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
  }
  .side-note {
    display: none;
  }
}
@media (max-width: 650px) {
  .order-detail-page {
    padding-top: 18px;
  }
  .order-hero {
    align-items: flex-start;
    flex-wrap: wrap;
    padding: 16px;
  }
  .order-hero-copy {
    flex-basis: calc(100% - 100px);
  }
  .order-hero-status {
    flex-basis: 100%;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    padding-top: 12px;
    border-top: 1px solid var(--bc-border);
  }
  .order-hero-status strong {
    font-size: 23px;
  }
  .order-state-panel,
  .review-panel,
  .order-info-panel {
    padding: 19px;
  }
  .info-list {
    grid-template-columns: 1fr;
    gap: 14px;
  }
  .action-panel {
    display: block;
  }
  .action-panel > .action-desc {
    margin-bottom: 18px;
  }
  .action-buttons {
    flex-direction: column;
  }
  .action-buttons .el-button {
    width: 100%;
  }
  .listing-link {
    margin-top: 18px;
    padding-top: 15px;
    border-top: 1px solid var(--bc-border);
  }
}
</style>
