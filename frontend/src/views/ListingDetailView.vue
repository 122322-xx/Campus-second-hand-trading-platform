<template>
  <div class="detail-page">
    <div class="container">
      <router-link class="back-link" to="/">
        <el-icon><ArrowLeft /></el-icon>
        返回找教材
      </router-link>

      <div v-if="loading" class="detail-loading">
        <div class="detail-skeleton-media"></div>
        <div class="detail-skeleton-copy">
          <div class="skeleton-line skeleton-line--sm"></div>
          <div class="skeleton-line skeleton-line--title"></div>
          <div class="skeleton-line"></div>
          <div class="skeleton-line skeleton-line--medium"></div>
          <div class="skeleton-line skeleton-line--price"></div>
        </div>
      </div>

      <EmptyState
        v-else-if="errorMessage"
        title="这本教材暂时看不到"
        :description="errorMessage"
      >
        <el-button native-type="button" @click="load">重新加载</el-button>
      </EmptyState>

      <template v-else-if="listing">
        <div class="detail-grid">
          <section class="media-column" aria-label="教材封面">
            <div class="media-frame">
              <BookCover
                :title="listing.title"
                :author="listing.author"
                :cover-url="listing.cover_url"
                size="lg"
              />
              <span class="media-stamp" aria-hidden="true">CAMPUS BOOK</span>
            </div>
            <div v-if="galleryImages.length" class="gallery-strip" aria-label="教材实拍">
              <img
                v-for="(image, index) in galleryImages"
                :key="`${image}-${index}`"
                :src="resolveAssetUrl(image)"
                :alt="`${listing.title} 实拍图 ${index + 1}`"
                loading="lazy"
              />
            </div>
            <div class="media-note">
              <span class="source-pill">
                <el-icon><View /></el-icon>
                v_public_listing
              </span>
              <span>公开信息由视图过滤，手机号与学号不会出现在这里。</span>
            </div>
          </section>

          <section class="copy-column">
            <div class="detail-topline">
              <span class="course-line">{{ listing.course_code }} · {{ listing.course_name }}</span>
              <StatusPill :label="listingStatusLabel(listing.status)" :tone="LISTING_STATUS_META[listing.status]?.tone" />
            </div>
            <h1>{{ listing.title }}</h1>
            <p class="detail-author">{{ listing.author }}</p>

            <div class="detail-tags">
              <span class="condition-pill" :class="`cond-${conditionTone(listing.condition_grade)}`">
                {{ conditionLabel(listing.condition_grade) }}
              </span>
              <span class="soft-tag">
                <el-icon><Location /></el-icon>
                {{ listing.campus }}
              </span>
              <span class="soft-tag">
                <el-icon><PriceTag /></el-icon>
                {{ listing.category_name }}
              </span>
            </div>

            <div class="price-panel">
              <div>
                <span class="price-caption">书循环价</span>
                <div class="price-main">
                  <strong>{{ formatMoney(listing.sale_price) }}</strong>
                  <s v-if="hasDiscount">{{ formatMoney(listing.original_price) }}</s>
                </div>
              </div>
              <div class="price-side">
                <span>ISBN</span>
                <strong>{{ listing.isbn }}</strong>
              </div>
            </div>

            <p v-if="listing.description" class="description">{{ listing.description }}</p>
            <p v-else class="description description--muted">卖家暂时没有留下补充说明，见面时可以再确认教材细节。</p>

            <div class="seller-strip">
              <span class="seller-avatar">{{ sellerInitial }}</span>
              <div>
                <small>发布者</small>
                <strong>{{ listing.seller_nickname }}</strong>
              </div>
              <span class="seller-time">{{ formatDateTime(listing.created_at) }} 发布</span>
            </div>

            <div class="action-row">
              <el-button
                class="reserve-button"
                type="primary"
                size="large"
                :loading="reserveLoading"
                :disabled="!canReserve"
                @click="reserve"
              >
                <el-icon v-if="!reserveLoading"><Tickets /></el-icon>
                {{ reserveLabel }}
              </el-button>
              <el-button
                v-if="isStudent"
                class="favorite-button"
                size="large"
                :loading="favoriteLoading"
                :class="{ 'is-favorite': favorite }"
                @click="toggleFavorite"
              >
                <el-icon><component :is="favorite ? StarFilled : Star" /></el-icon>
                {{ favorite ? '已收藏' : '收藏' }}
              </el-button>
              <router-link v-if="isStudent" class="ai-link" :to="{ name: 'ai-pricing', query: { listing_id: listing.listing_id } }">
                <el-icon><MagicStick /></el-icon>
                AI 估价参考
              </router-link>
            </div>

            <p v-if="reserveHint" class="reserve-hint">{{ reserveHint }}</p>

            <div class="detail-meta">
              <div>
                <span>课程</span>
                <strong>{{ listing.course_name }}</strong>
              </div>
              <div>
                <span>分类</span>
                <strong>{{ listing.category_name }}</strong>
              </div>
              <div>
                <span>原价</span>
                <strong>{{ formatMoney(listing.original_price) }}</strong>
              </div>
              <div>
                <span>上架时间</span>
                <strong>{{ formatDate(listing.created_at) }}</strong>
              </div>
            </div>

            <div class="trade-note">
              <el-icon><CircleCheck /></el-icon>
              <p>线上预约 · 线下见面确认 · 不接真实支付。预约成功后，卖家确认前请留意订单状态。</p>
            </div>
          </section>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  CircleCheck,
  Location,
  MagicStick,
  PriceTag,
  Star,
  StarFilled,
  Tickets,
  View,
} from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import EmptyState from '@/components/EmptyState.vue'
import StatusPill from '@/components/StatusPill.vue'
import { listingApi, orderApi } from '@/api'
import { getErrorMessage, resolveAssetUrl } from '@/api/http'
import { useAuth } from '@/stores/auth'
import {
  LISTING_STATUS_META,
  conditionLabel,
  conditionTone,
  formatDate,
  formatDateTime,
  formatMoney,
  listingStatusLabel,
  randomIdempotencyKey,
} from '@/utils/format'

const props = defineProps({
  id: { type: String, required: true },
})

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const listing = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const favorite = ref(false)
const favoriteLoading = ref(false)
const reserveLoading = ref(false)
const isOwn = ref(false)

let pendingReserveKey = null

const listingId = computed(() => Number(props.id))
const isStudent = computed(() => auth.isStudent.value)
const isAvailable = computed(() => listing.value?.status === 'AVAILABLE')

const hasDiscount = computed(
  () => Number(listing.value?.original_price) > Number(listing.value?.sale_price),
)
const sellerInitial = computed(() => Array.from(listing.value?.seller_nickname || '书')[0] || '书')
const galleryImages = computed(() => {
  const photos = listing.value?.photos || []
  return photos.filter((url) => url && !/^\/uploads\/demo\//.test(url))
})

const canReserve = computed(() => {
  if (!listing.value || !isAvailable.value) return false
  if (!auth.isAuthenticated()) return true
  return isStudent.value && !isOwn.value
})

const reserveLabel = computed(() => {
  if (!isAvailable.value) {
    if (listing.value?.status === 'OFFLINE') return '已下架'
    if (listing.value?.status === 'COMPLETED') return '已成交'
    return '当前不可预约'
  }
  if (!auth.isAuthenticated()) return '登录后预约'
  if (!isStudent.value) return '当前角色不能预约'
  if (isOwn.value) return '这是你的挂牌'
  return '预约这本教材'
})

const reserveHint = computed(() => {
  if (!isAvailable.value) return ''
  if (isOwn.value) return '你可以在「我的挂牌」中改价、下架或查看预约。'
  if (!auth.isAuthenticated()) return '登录后提交预约，同一账号不会重复占用同一本教材。'
  if (!isStudent.value) return '学生账号可以发布和预约，管理员/审计员请使用验收中心。'
  return ''
})

function routeToLogin() {
  router.push({ name: 'login', query: { redirect: route.fullPath } })
}

async function loadContext() {
  if (!auth.isAuthenticated() || !isStudent.value) {
    favorite.value = false
    isOwn.value = false
    return
  }
  const [favoritesResult, mineResult] = await Promise.allSettled([
    listingApi.favorites({ page_size: 100 }),
    listingApi.mine({ page_size: 100 }),
  ])
  favorite.value =
    favoritesResult.status === 'fulfilled' &&
    (favoritesResult.value.items || []).some((item) => item.listing_id === listingId.value)
  isOwn.value =
    mineResult.status === 'fulfilled' &&
    (mineResult.value.items || []).some((item) => item.listing_id === listingId.value)
}

async function load() {
  loading.value = true
  errorMessage.value = ''
  listing.value = null
  pendingReserveKey = null
  try {
    listing.value = await listingApi.detail(listingId.value)
    await loadContext()
  } catch (error) {
    errorMessage.value = getErrorMessage(error, '教材详情加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function toggleFavorite() {
  if (!auth.isAuthenticated()) {
    routeToLogin()
    return
  }
  if (!isStudent.value) {
    ElMessage.warning('当前角色不能收藏教材')
    return
  }
  if (favoriteLoading.value) return
  favoriteLoading.value = true
  try {
    if (favorite.value) {
      await listingApi.removeFavorite(listingId.value)
      favorite.value = false
      ElMessage.success('已取消收藏')
    } else {
      await listingApi.addFavorite(listingId.value)
      favorite.value = true
      ElMessage.success('已收藏')
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '收藏操作失败'))
  } finally {
    favoriteLoading.value = false
  }
}

async function reserve() {
  if (!listing.value) return
  if (!auth.isAuthenticated()) {
    routeToLogin()
    return
  }
  if (!isStudent.value) {
    ElMessage.warning('请使用学生账号预约教材')
    return
  }
  if (isOwn.value) {
    ElMessage.info('不能预约自己发布的教材')
    return
  }
  if (!isAvailable.value) {
    ElMessage.warning('这本教材当前不可预约，请刷新状态')
    return
  }

  try {
    await ElMessageBox.confirm(
      `预约《${listing.value.title}》，金额 ${formatMoney(listing.value.sale_price)}。预约后挂牌会为你保留，等待卖家确认见面。`,
      '确认预约',
      {
        confirmButtonText: '确认预约',
        cancelButtonText: '再想想',
        type: 'info',
      },
    )
  } catch {
    return
  }

  if (!pendingReserveKey) pendingReserveKey = randomIdempotencyKey()
  reserveLoading.value = true
  try {
    const order = await orderApi.create(listingId.value, pendingReserveKey)
    pendingReserveKey = null
    ElMessage.success(order.replayed ? '已找回你之前提交的预约' : '预约成功，等待卖家确认')
    await router.push({ name: 'order-detail', params: { id: order.order_id } })
  } catch (error) {
    const keepKey =
      error.status === 0 || error.status >= 500 || ['RETRY_TRANSACTION'].includes(error.code)
    if (!keepKey) {
      pendingReserveKey = null
      await load()
    }
    ElMessage.error(getErrorMessage(error, '预约失败，请稍后重试'))
  } finally {
    reserveLoading.value = false
  }
}

watch(
  () => props.id,
  () => {
    load()
  },
  { immediate: true },
)

watch(
  () => auth.state.token,
  () => {
    if (!loading.value) loadContext()
  },
)
</script>

<style scoped>
.detail-page {
  padding: 26px 0 70px;
}
.back-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 24px;
  color: var(--bc-muted);
  font-size: 13px;
  font-weight: 600;
  transition: color 0.2s ease;
}
.back-link:hover {
  color: var(--bc-primary);
}
.detail-grid {
  display: grid;
  grid-template-columns: minmax(280px, 0.88fr) minmax(0, 1.12fr);
  align-items: start;
  gap: 64px;
}
.media-column {
  position: sticky;
  top: 104px;
}
.media-frame {
  position: relative;
  max-width: 480px;
  margin-inline: auto;
  padding: 18px;
  background: rgba(255, 253, 248, 0.62);
  border: 1px solid var(--bc-border);
  border-radius: 28px;
  box-shadow: var(--bc-shadow-md);
  transform: rotate(-1deg);
}
.media-frame :deep(.book-cover) {
  border-radius: 16px;
}
.media-stamp {
  position: absolute;
  right: 16px;
  bottom: 16px;
  padding: 6px 11px;
  color: var(--bc-primary-deep);
  font-family: 'Segoe UI', sans-serif;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.16em;
  background: rgba(255, 253, 248, 0.92);
  border-radius: 999px;
}
.gallery-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  max-width: 420px;
  margin: 20px auto 0;
}
.gallery-strip img {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
  border-radius: 12px;
  border: 1px solid var(--bc-border);
}
.media-note {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  max-width: 380px;
  margin: 24px auto 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  line-height: 1.7;
  text-align: center;
}
.copy-column {
  padding-top: 7px;
}
.detail-topline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}
.course-line {
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.05em;
}
.copy-column h1 {
  margin: 18px 0 0;
  font-size: clamp(32px, 4.4vw, 55px);
  line-height: 1.18;
  letter-spacing: -0.03em;
}
.detail-author {
  margin: 12px 0 0;
  color: var(--bc-muted);
  font-size: 15px;
}
.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 22px;
}
.condition-pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 11px;
  color: var(--cond-color);
  font-size: 12px;
  font-weight: 700;
  background: var(--cond-bg);
  border-radius: 999px;
}
.cond-new {
  --cond-color: #1e6b4c;
  --cond-bg: #e6f3ea;
}
.cond-like-new {
  --cond-color: #2d657d;
  --cond-bg: #e8f2f6;
}
.cond-good {
  --cond-color: #83600f;
  --cond-bg: #f8f0dc;
}
.cond-fair {
  --cond-color: #8b5a37;
  --cond-bg: #f7eee5;
}
.cond-poor {
  --cond-color: #86504e;
  --cond-bg: #f7e9e8;
}
.soft-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 10px;
  color: var(--bc-ink-soft);
  font-size: 12px;
  background: rgba(31, 42, 36, 0.045);
  border-radius: 999px;
}
.soft-tag .el-icon {
  color: var(--bc-primary);
}
.price-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin-top: 28px;
  padding: 23px 25px;
  background: linear-gradient(108deg, rgba(255, 253, 248, 0.95), rgba(246, 235, 215, 0.68));
  border: 1px solid rgba(170, 101, 31, 0.17);
  border-radius: var(--bc-radius-md);
}
.price-caption,
.price-side span {
  display: block;
  color: var(--bc-muted);
  font-size: 11px;
}
.price-main {
  display: flex;
  align-items: baseline;
  gap: 11px;
  margin-top: 5px;
}
.price-main strong {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 40px;
  line-height: 1;
}
.price-main s {
  color: #979f98;
  font-size: 13px;
}
.price-side {
  padding-left: 24px;
  text-align: right;
  border-left: 1px solid rgba(170, 101, 31, 0.19);
}
.price-side strong {
  display: block;
  margin-top: 6px;
  color: var(--bc-ink-soft);
  font-family: Consolas, monospace;
  font-size: 13px;
  letter-spacing: 0.05em;
}
.description {
  margin: 24px 0 0;
  color: var(--bc-ink-soft);
  font-size: 14px;
  line-height: 1.9;
  white-space: pre-wrap;
}
.description--muted {
  color: var(--bc-muted);
}
.seller-strip {
  display: flex;
  align-items: center;
  gap: 11px;
  margin-top: 28px;
  padding: 15px 0;
  border-top: 1px solid var(--bc-border);
  border-bottom: 1px solid var(--bc-border);
}
.seller-avatar {
  display: inline-grid;
  place-items: center;
  width: 41px;
  height: 41px;
  color: #fff8ec;
  font-family: var(--bc-font-heading);
  font-size: 19px;
  background: linear-gradient(145deg, #cb965a, #936235);
  border-radius: 50%;
}
.seller-strip div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.seller-strip small {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.seller-strip strong {
  font-size: 13px;
}
.seller-time {
  margin-left: auto;
  color: var(--bc-muted-light);
  font-size: 11px;
}
.action-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-top: 25px;
}
.reserve-button {
  min-width: 180px;
  letter-spacing: 0.04em;
}
.favorite-button.is-favorite {
  color: var(--bc-accent-strong);
  border-color: rgba(170, 101, 31, 0.3);
}
.ai-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 10px 8px;
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
}
.reserve-hint {
  margin: 11px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
}
.detail-meta {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-top: 28px;
  padding-top: 21px;
  border-top: 1px solid var(--bc-border);
}
.detail-meta div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.detail-meta span {
  color: var(--bc-muted-light);
  font-size: 11px;
}
.detail-meta strong {
  overflow: hidden;
  color: var(--bc-ink-soft);
  font-size: 12px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.trade-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px 14px;
  margin-top: 23px;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.65;
  background: rgba(31, 111, 92, 0.045);
  border-radius: 12px;
}
.trade-note .el-icon {
  flex: none;
  margin-top: 2px;
  color: var(--bc-primary);
}
.trade-note p {
  margin: 0;
}
.detail-loading {
  display: grid;
  grid-template-columns: 0.88fr 1.12fr;
  gap: 64px;
  align-items: start;
}
.detail-skeleton-media {
  aspect-ratio: 3 / 4;
  max-width: 460px;
  margin-inline: auto;
  background: linear-gradient(110deg, #e6e1d7 25%, #f4f0e7 38%, #e6e1d7 55%);
  background-size: 300% 100%;
  border-radius: 26px;
  animation: detail-shine 1.5s ease infinite;
}
.detail-skeleton-copy {
  padding-top: 25px;
}
.skeleton-line {
  height: 14px;
  margin-bottom: 16px;
  background: #e8e3d9;
  border-radius: 6px;
  animation: detail-shine 1.5s ease infinite;
}
.skeleton-line--sm {
  width: 28%;
  height: 10px;
}
.skeleton-line--title {
  width: 78%;
  height: 40px;
}
.skeleton-line--medium {
  width: 56%;
}
.skeleton-line--price {
  width: 48%;
  height: 70px;
  margin-top: 30px;
}
@keyframes detail-shine {
  to {
    background-position: -300% 0;
  }
}
@media (max-width: 950px) {
  .detail-grid,
  .detail-loading {
    grid-template-columns: 1fr;
    gap: 32px;
  }
  .media-column {
    position: static;
    max-width: 480px;
    margin-inline: auto;
  }
  .copy-column {
    max-width: 680px;
    margin-inline: auto;
  }
}
@media (max-width: 600px) {
  .detail-page {
    padding-top: 18px;
  }
  .price-panel {
    align-items: flex-start;
    flex-direction: column;
    padding: 19px;
  }
  .price-side {
    padding-top: 12px;
    padding-left: 0;
    text-align: left;
    border-top: 1px solid rgba(170, 101, 31, 0.19);
    border-left: 0;
  }
  .detail-meta {
    grid-template-columns: 1fr 1fr;
  }
  .seller-time {
    display: none;
  }
  .action-row {
    align-items: stretch;
  }
  .reserve-button,
  .favorite-button {
    flex: 1;
    min-width: 0;
  }
}
</style>
