<template>
  <div class="home-page">
    <section class="hero">
      <div class="container hero-inner">
        <div class="hero-copy">
          <p class="eyebrow">CAMPUS BOOK CIRCULATION</p>
          <h1>让教材在校园里，<br /><em>多走一程。</em></h1>
          <p class="hero-lead">
            读完的教材不必沉睡在书架。找到下一门课需要的它，也把用过的那一本交给下一位同学。
          </p>
          <form class="hero-search" @submit.prevent="searchFromHero">
            <el-input
              v-model="filters.q"
              size="large"
              clearable
              maxlength="100"
              placeholder="搜索书名、作者、课程或 ISBN"
              :prefix-icon="Search"
              aria-label="搜索教材"
            />
            <el-button type="primary" size="large" native-type="submit" :loading="loading">找教材</el-button>
          </form>
          <div class="hero-metrics">
            <div>
              <strong>{{ shellLoading ? '—' : formatNumber(availableTotal) }}</strong>
              <span>在售教材</span>
            </div>
            <i></i>
            <div>
              <strong>{{ shellLoading ? '—' : formatNumber(availableCourses) }}</strong>
              <span>有书课程</span>
            </div>
            <i></i>
            <div>
              <strong>{{ shellLoading ? '—' : formatNumber(repeatBuyers) }}</strong>
              <span>复购买家</span>
            </div>
          </div>
          <div class="hero-links">
            <router-link class="hero-text-link" to="/insights">
              看看教材都流向了哪里
              <el-icon><ArrowRight /></el-icon>
            </router-link>
            <router-link class="hero-text-link hero-text-link--accent" to="/ai">
              <el-icon><MagicStick /></el-icon>
              不知道卖多少？试试 AI 估价
            </router-link>
          </div>
        </div>

        <div class="hero-stage">
          <div class="stage-orbit stage-orbit--one"></div>
          <div class="stage-orbit stage-orbit--two"></div>
          <div class="stage-head">
            <span class="source-pill"><span class="live-dot"></span>LIVE</span>
            <span>正在书循环里流转</span>
          </div>
          <div v-if="featured.length" class="book-stack">
            <router-link
              v-for="(item, index) in featured"
              :key="item.listing_id"
              :to="{ name: 'listing-detail', params: { id: item.listing_id } }"
              class="stack-book"
              :class="`stack-book--${index}`"
              :aria-label="`查看《${item.title}》`"
            >
              <BookCover :title="item.title" :author="item.author" :cover-url="item.cover_url" />
              <span class="stack-price">{{ formatMoney(item.sale_price) }}</span>
            </router-link>
          </div>
          <div v-else class="book-stack book-stack--loading" aria-hidden="true">
            <div class="stack-book stack-book--0"></div>
            <div class="stack-book stack-book--1"></div>
            <div class="stack-book stack-book--2"></div>
          </div>
          <div class="stage-foot">
            <span>线上预约</span>
            <i></i>
            <span>线下见面</span>
            <i></i>
            <span>不接真实支付</span>
          </div>
        </div>
      </div>
      <div class="hero-marquee" aria-hidden="true">
        <span>发布</span><b>·</b><span>预约</span><b>·</b><span>交接</span><b>·</b><span>评价</span><b>·</b><span>再流转</span>
      </div>
    </section>

    <section id="browse" class="browse-section">
      <div class="container">
        <div class="browse-heading">
          <div>
            <p class="eyebrow">FIND YOUR NEXT BOOK</p>
            <h2>从下一门课开始找</h2>
          </div>
          <span class="source-pill">
            <el-icon><DataAnalysis /></el-icon>
            数据源：v_public_listing
          </span>
        </div>

        <form class="filter-panel" @submit.prevent="applyFilters">
          <div class="filter-top">
            <div class="filter-title">
              <span class="filter-index">01</span>
              <div>
                <strong>筛选条件</strong>
                <small>{{ activeFilterCount ? `已设置 ${activeFilterCount} 项条件` : '不限条件，看看全部在售教材' }}</small>
              </div>
            </div>
            <div class="filter-actions">
              <el-button native-type="button" text @click="resetFilters">清空筛选</el-button>
              <el-button type="primary" native-type="submit" :loading="loading">应用筛选</el-button>
            </div>
          </div>

          <div class="filter-grid">
            <label class="filter-field filter-field--keyword">
              <span>关键词</span>
              <el-input
                v-model="filters.q"
                clearable
                maxlength="100"
                placeholder="书名、作者、课程或 ISBN"
                :prefix-icon="Search"
              />
            </label>
            <label class="filter-field">
              <span>课程</span>
              <el-select v-model="filters.course_id" clearable filterable placeholder="全部课程">
                <el-option
                  v-for="course in courseOptions"
                  :key="course.course_id"
                  :label="`${course.course_code} · ${course.course_name}`"
                  :value="course.course_id"
                />
              </el-select>
            </label>
            <label class="filter-field">
              <span>分类</span>
              <el-select v-model="filters.category_id" clearable filterable placeholder="全部分类">
                <el-option
                  v-for="category in categoryOptions"
                  :key="category.category_id"
                  :label="category.category_name"
                  :value="category.category_id"
                />
              </el-select>
            </label>
            <label class="filter-field">
              <span>校区</span>
              <el-select
                v-model="filters.campus"
                clearable
                filterable
                allow-create
                default-first-option
                placeholder="全部校区"
              >
                <el-option v-for="campus in campusOptions" :key="campus" :label="campus" :value="campus" />
              </el-select>
            </label>
            <label class="filter-field">
              <span>成色</span>
              <el-select v-model="filters.condition_grade" clearable placeholder="全部成色">
                <el-option v-for="item in CONDITION_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </label>
            <div class="filter-field">
              <span>价格范围</span>
              <div class="price-range">
                <el-input-number
                  v-model="filters.min_price"
                  :controls="false"
                  :min="0"
                  :max="99999"
                  :precision="2"
                  :step="0.01"
                  :value-on-clear="null"
                  placeholder="最低价"
                  aria-label="最低价"
                />
                <em>—</em>
                <el-input-number
                  v-model="filters.max_price"
                  :controls="false"
                  :min="0"
                  :max="99999"
                  :precision="2"
                  :step="0.01"
                  :value-on-clear="null"
                  placeholder="最高价"
                  aria-label="最高价"
                />
              </div>
            </div>
            <label class="filter-field">
              <span>排序</span>
              <el-select v-model="filters.sort">
                <el-option v-for="item in SORT_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
              </el-select>
            </label>
          </div>
        </form>

        <div class="results-head">
          <div>
            <h2>{{ loading ? '正在翻找书架…' : resultsTitle }}</h2>
            <p v-if="lastLoadedAt" class="results-note">
              更新于 {{ lastLoadedAt }} · 每页 {{ pageSize }} 条
            </p>
          </div>
          <span v-if="total > 0 && !loading" class="results-total">
            <strong>{{ formatNumber(total) }}</strong> 本匹配
          </span>
        </div>

        <el-alert
          v-if="errorMessage"
          class="results-alert"
          type="error"
          :closable="false"
          show-icon
          :title="errorMessage"
        >
          <template #default>
            <el-button class="retry-button" type="primary" plain size="small" @click="runSearch({ syncUrl: false })">
              再试一次
            </el-button>
          </template>
        </el-alert>

        <div v-if="loading" class="listing-grid" aria-label="正在加载教材">
          <div v-for="index in 8" :key="index" class="listing-skeleton">
            <div class="skeleton-cover"></div>
            <div class="skeleton-line skeleton-line--short"></div>
            <div class="skeleton-line"></div>
            <div class="skeleton-line skeleton-line--medium"></div>
          </div>
        </div>

        <template v-else-if="!errorMessage && listings.length">
          <div class="listing-grid">
            <ListingCard v-for="item in listings" :key="item.listing_id" :listing="item" />
          </div>
          <div v-if="total > pageSize" class="pagination-wrap">
            <el-pagination
              background
              layout="prev, pager, next"
              :current-page="filters.page"
              :page-size="pageSize"
              :total="total"
              @current-change="changePage"
            />
          </div>
        </template>

        <EmptyState
          v-else-if="!loading && !errorMessage"
          title="这一排书架暂时空着"
          description="换个关键词、放宽价格范围，或者清空筛选条件再找找。也可以把你手里的教材发布出来。"
        >
          <el-button native-type="button" @click="resetFilters">清空筛选</el-button>
          <router-link class="empty-link" to="/publish">去发布教材</router-link>
        </EmptyState>
      </div>
    </section>

    <section class="home-note">
      <div class="container note-inner">
        <div>
          <p class="eyebrow">HOW IT WORKS</p>
          <h2>一本书的下一站</h2>
        </div>
        <ol class="note-steps">
          <li>
            <span>01</span>
            <div>
              <strong>发布</strong>
              <p>写清版本、成色和价格，让需要的人一眼看懂。</p>
            </div>
          </li>
          <li>
            <span>02</span>
            <div>
              <strong>预约</strong>
              <p>同一本教材只保留一个有效预约，卖家确认后见面。</p>
            </div>
          </li>
          <li>
            <span>03</span>
            <div>
              <strong>交接与评价</strong>
              <p>线下完成交易，买家留下评价，再开启下一次流转。</p>
            </div>
          </li>
        </ol>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, DataAnalysis, MagicStick, Search } from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import ListingCard from '@/components/ListingCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import { catalogApi, listingApi, statsApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuth } from '@/stores/auth'
import {
  CONDITION_LABELS,
  CONDITION_OPTIONS,
  SORT_OPTIONS,
  formatDateTime,
  formatMoney,
  formatNumber,
} from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const pageSize = 12
const filters = reactive({
  q: '',
  course_id: null,
  category_id: null,
  campus: '',
  condition_grade: null,
  min_price: null,
  max_price: null,
  sort: 'latest',
  page: 1,
})

const loading = ref(false)
const shellLoading = ref(true)
const errorMessage = ref('')
const listings = ref([])
const total = ref(0)
const lastLoadedAt = ref('')
const previewItems = ref([])
const availableTotal = ref(0)
const availableCourses = ref(0)
const repeatBuyers = ref(0)
const courseOptions = ref([])
const categoryOptions = ref([])
const campusOptions = ref([])

let initialized = false
let ignoreRouteSync = false
let searchSequence = 0

const featured = computed(() => previewItems.value.slice(0, 3))

const activeFilterCount = computed(() => {
  let count = 0
  if (filters.q.trim()) count += 1
  if (filters.course_id) count += 1
  if (filters.category_id) count += 1
  if (filters.campus) count += 1
  if (filters.condition_grade) count += 1
  if (filters.min_price !== null || filters.max_price !== null) count += 1
  return count
})

const resultsTitle = computed(() => {
  if (!total.value) return '没有找到匹配的教材'
  return auth.isAuthenticated.value ? '找到这些可以预约的教材' : '找到这些在售教材'
})

function text(value) {
  return typeof value === 'string' ? value : ''
}

function positiveNumber(value) {
  const raw = Array.isArray(value) ? value[0] : value
  if (raw === undefined || raw === null || raw === '') return null
  const number = Number(raw)
  return Number.isFinite(number) && number > 0 ? number : null
}

function integer(value) {
  const number = positiveNumber(value)
  return number ? Math.floor(number) : 1
}

function applyQueryToForm(query) {
  filters.q = text(query.q)
  filters.course_id = positiveNumber(query.course_id)
  filters.category_id = positiveNumber(query.category_id)
  filters.campus = text(query.campus)
  filters.condition_grade = CONDITION_LABELS[text(query.condition_grade)] ? text(query.condition_grade) : null
  filters.min_price = positiveNumber(query.min_price)
  filters.max_price = positiveNumber(query.max_price)
  filters.sort = SORT_OPTIONS.some((item) => item.value === query.sort) ? query.sort : 'latest'
  filters.page = integer(query.page)
}

function formToQuery() {
  const query = {}
  const keyword = filters.q.trim()
  if (keyword) query.q = keyword
  if (filters.course_id) query.course_id = String(filters.course_id)
  if (filters.category_id) query.category_id = String(filters.category_id)
  if (filters.campus.trim()) query.campus = filters.campus.trim()
  if (filters.condition_grade) query.condition_grade = filters.condition_grade
  if (filters.min_price !== null) query.min_price = String(filters.min_price)
  if (filters.max_price !== null) query.max_price = String(filters.max_price)
  if (filters.sort !== 'latest') query.sort = filters.sort
  if (filters.page > 1) query.page = String(filters.page)
  return query
}

function formToParams() {
  const params = {
    sort: filters.sort,
    page: filters.page,
    page_size: pageSize,
  }
  const keyword = filters.q.trim()
  if (keyword) params.q = keyword
  if (filters.course_id) params.course_id = filters.course_id
  if (filters.category_id) params.category_id = filters.category_id
  if (filters.campus.trim()) params.campus = filters.campus.trim()
  if (filters.condition_grade) params.condition_grade = filters.condition_grade
  if (filters.min_price !== null) params.min_price = filters.min_price
  if (filters.max_price !== null) params.max_price = filters.max_price
  return params
}

function validPriceRange() {
  if (filters.min_price !== null && filters.max_price !== null && filters.min_price > filters.max_price) {
    ElMessage.warning('价格下限不能高于上限')
    return false
  }
  return true
}

function scrollToBrowse() {
  document.getElementById('browse')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function runSearch({ syncUrl = true, resetPage = false, scroll = false } = {}) {
  if (!validPriceRange()) return
  if (resetPage) filters.page = 1
  if (scroll) scrollToBrowse()
  const sequence = ++searchSequence
  loading.value = true
  errorMessage.value = ''
  try {
    const data = await listingApi.list(formToParams())
    if (sequence !== searchSequence) return
    listings.value = data.items || []
    total.value = data.total || 0
    lastLoadedAt.value = formatDateTime(new Date())
    if (syncUrl) await syncUrlNow()
  } catch (error) {
    if (sequence !== searchSequence) return
    listings.value = []
    total.value = 0
    errorMessage.value = getErrorMessage(error, '教材列表加载失败，请稍后重试')
  } finally {
    if (sequence === searchSequence) loading.value = false
  }
}

function syncUrlNow() {
  ignoreRouteSync = true
  return router
    .replace({ name: 'home', query: formToQuery() })
    .catch(() => {})
    .finally(async () => {
      await nextTick()
      ignoreRouteSync = false
    })
}

function applyFilters() {
  runSearch({ syncUrl: true, resetPage: true })
}

function searchFromHero() {
  runSearch({ syncUrl: true, resetPage: true, scroll: true })
}

function resetFilters() {
  filters.q = ''
  filters.course_id = null
  filters.category_id = null
  filters.campus = ''
  filters.condition_grade = null
  filters.min_price = null
  filters.max_price = null
  filters.sort = 'latest'
  filters.page = 1
  runSearch({ syncUrl: true })
}

function changePage(page) {
  filters.page = page
  runSearch({ syncUrl: true })
}

async function loadShell() {
  shellLoading.value = true
  const [categoriesResult, coursesResult, overviewResult, previewResult] = await Promise.allSettled([
    catalogApi.categories(),
    catalogApi.courses({ available_only: true }),
    statsApi.overview(),
    listingApi.list({ page_size: 100, sort: 'latest' }),
  ])
  if (categoriesResult.status === 'fulfilled') {
    categoryOptions.value = categoriesResult.value || []
  }
  if (coursesResult.status === 'fulfilled') {
    courseOptions.value = coursesResult.value || []
    availableCourses.value = courseOptions.value.length
  }
  if (overviewResult.status === 'fulfilled') {
    repeatBuyers.value = overviewResult.value?.repeat_buyers || 0
  }
  if (previewResult.status === 'fulfilled') {
    const data = previewResult.value
    previewItems.value = data.items || []
    availableTotal.value = data.total || 0
    campusOptions.value = Array.from(new Set(previewItems.value.map((item) => item.campus).filter(Boolean))).sort()
  }
  shellLoading.value = false
}

watch(
  () => route.query,
  (query) => {
    if (!initialized || ignoreRouteSync) return
    applyQueryToForm(query)
    runSearch({ syncUrl: false })
  },
)

onMounted(async () => {
  if (route.query.forbidden) {
    ElMessage.warning('当前账号没有访问该页面的权限')
    const rest = { ...route.query }
    delete rest.forbidden
    await router.replace({ name: 'home', query: rest }).catch(() => {})
  }
  applyQueryToForm(route.query)
  initialized = true
  await Promise.allSettled([loadShell(), runSearch({ syncUrl: false })])
})
</script>

<style scoped>
.hero {
  position: relative;
  overflow: hidden;
  background:
    radial-gradient(800px 440px at 83% 0%, rgba(214, 154, 78, 0.16), transparent 68%),
    linear-gradient(180deg, rgba(250, 246, 238, 0.72), rgba(245, 240, 230, 0));
}
.hero::before {
  content: 'BOOKS';
  position: absolute;
  top: 36px;
  left: -30px;
  color: rgba(31, 42, 36, 0.035);
  font-family: Georgia, serif;
  font-size: clamp(100px, 15vw, 220px);
  font-weight: 700;
  line-height: 1;
  letter-spacing: -0.08em;
  pointer-events: none;
}
.hero-inner {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: minmax(0, 1.06fr) minmax(380px, 0.94fr);
  align-items: center;
  gap: 60px;
  padding-top: 72px;
  padding-bottom: 58px;
}
.hero-copy {
  padding-bottom: 12px;
}
.hero h1 {
  margin: 0;
  font-size: clamp(44px, 5.5vw, 76px);
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.03em;
  color: var(--bc-ink);
}
.hero h1 em {
  color: var(--bc-primary);
  font-style: normal;
}
.hero-lead {
  max-width: 560px;
  margin: 26px 0 0;
  color: var(--bc-ink-soft);
  font-size: 16px;
  line-height: 1.95;
}
.hero-search {
  display: flex;
  align-items: center;
  gap: 10px;
  max-width: 590px;
  padding: 8px;
  margin-top: 32px;
  background: var(--bc-surface-strong);
  border: 1px solid rgba(31, 42, 36, 0.09);
  border-radius: 18px;
  box-shadow: 0 18px 45px rgba(31, 42, 36, 0.09);
}
.hero-search :deep(.el-input__wrapper) {
  border-radius: 12px;
  box-shadow: none;
  background: transparent;
}
.hero-search :deep(.el-input__inner) {
  height: 44px;
  font-size: 15px;
}
.hero-search .el-button {
  flex: none;
  border-radius: 12px;
  letter-spacing: 0.08em;
}
.hero-metrics {
  display: flex;
  align-items: center;
  gap: 27px;
  margin-top: 35px;
}
.hero-metrics div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.hero-metrics strong {
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 27px;
  line-height: 1;
}
.hero-metrics span {
  color: var(--bc-muted);
  font-size: 12px;
}
.hero-metrics i {
  width: 1px;
  height: 31px;
  background: var(--bc-border);
}
.hero-links {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 26px;
  margin-top: 30px;
}
.hero-text-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
  transition: gap 0.2s ease;
}
.hero-text-link:hover {
  gap: 8px;
}
.hero-text-link--accent {
  color: var(--bc-accent-strong);
}
.hero-stage {
  position: relative;
  min-height: 520px;
  isolation: isolate;
}
.stage-head {
  position: absolute;
  top: 14px;
  left: 8px;
  z-index: 3;
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--bc-muted);
  font-size: 11px;
}
.live-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 0 3px rgba(31, 111, 92, 0.13);
}
.stage-orbit {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
}
.stage-orbit--one {
  top: 38px;
  right: -8px;
  width: 470px;
  height: 470px;
  background:
    radial-gradient(circle at 50% 50%, rgba(255, 253, 248, 0.66) 0 44%, transparent 45%),
    conic-gradient(from 30deg, rgba(31, 111, 92, 0.12), transparent 30%, rgba(214, 154, 78, 0.2) 60%, transparent 88%);
  opacity: 0.95;
}
.stage-orbit--two {
  top: 108px;
  right: 60px;
  width: 330px;
  height: 330px;
  border: 1px dashed rgba(31, 111, 92, 0.22);
}
.book-stack {
  position: absolute;
  top: 80px;
  right: 16px;
  width: 370px;
  height: 410px;
}
.stack-book {
  position: absolute;
  top: 0;
  left: 28px;
  display: block;
  width: 218px;
  height: 292px;
  border-radius: 14px;
  box-shadow: 0 28px 50px rgba(31, 42, 36, 0.17);
  transition: transform 0.3s ease;
}
.stack-book :deep(.book-cover) {
  height: 100%;
  border-radius: 14px;
}
.stack-book--0 {
  z-index: 3;
  transform: rotate(-3deg);
}
.stack-book--1 {
  z-index: 2;
  top: 40px;
  left: -4px;
  transform: rotate(-13deg);
}
.stack-book--2 {
  z-index: 1;
  top: 44px;
  left: 76px;
  transform: rotate(9deg);
}
.stack-book:hover {
  z-index: 4;
  transform: translateY(-8px) rotate(0deg);
}
.stack-price {
  position: absolute;
  right: -12px;
  bottom: 22px;
  z-index: 2;
  padding: 7px 11px;
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 15px;
  font-weight: 700;
  background: var(--bc-surface);
  border: 1px solid rgba(31, 42, 36, 0.08);
  border-radius: 999px;
  box-shadow: 0 10px 20px rgba(31, 42, 36, 0.13);
  transform: rotate(1deg);
}
.stack-book--1 .stack-price {
  right: 3px;
  bottom: 16px;
}
.stack-book--2 .stack-price {
  right: -16px;
  bottom: 20px;
}
.book-stack--loading .stack-book {
  background: linear-gradient(135deg, rgba(31, 111, 92, 0.19), rgba(214, 154, 78, 0.1));
  border: 1px solid rgba(31, 42, 36, 0.06);
  animation: stack-pulse 1.6s ease-in-out infinite;
}
.book-stack--loading .stack-book--1 {
  animation-delay: 0.2s;
}
.book-stack--loading .stack-book--2 {
  animation-delay: 0.4s;
}
@keyframes stack-pulse {
  50% {
    opacity: 0.55;
  }
}
.stage-foot {
  position: absolute;
  right: 10px;
  bottom: 12px;
  display: flex;
  align-items: center;
  gap: 9px;
  color: var(--bc-muted);
  font-size: 11px;
}
.stage-foot i {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--bc-accent);
}
.hero-marquee {
  display: flex;
  justify-content: center;
  gap: 22px;
  padding: 15px 0 16px;
  color: rgba(255, 248, 236, 0.68);
  font-family: var(--bc-font-heading);
  font-size: 13px;
  letter-spacing: 0.22em;
  background: var(--bc-primary-deep);
}
.hero-marquee b {
  color: var(--bc-accent);
}
.browse-section {
  padding: 32px 0 72px;
  scroll-margin-top: 90px;
}
.browse-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 22px;
}
.browse-heading h2 {
  margin: 0;
  font-size: clamp(28px, 3.6vw, 42px);
  line-height: 1.2;
}
.filter-panel {
  padding: 22px 24px 20px;
  background: rgba(255, 253, 248, 0.76);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: var(--bc-shadow-sm);
}
.filter-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--bc-border);
}
.filter-title {
  display: flex;
  align-items: center;
  gap: 12px;
}
.filter-index {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  color: var(--bc-primary);
  font-family: Georgia, serif;
  font-size: 13px;
  border: 1px solid rgba(31, 111, 92, 0.23);
  border-radius: 50%;
}
.filter-title strong,
.filter-title small {
  display: block;
}
.filter-title strong {
  font-size: 14px;
}
.filter-title small {
  margin-top: 2px;
  color: var(--bc-muted);
  font-size: 11px;
}
.filter-actions {
  display: flex;
  align-items: center;
  gap: 5px;
}
.filter-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 17px 16px;
  padding-top: 20px;
}
.filter-field {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}
.filter-field > span {
  color: var(--bc-ink-soft);
  font-size: 12px;
  font-weight: 700;
}
.filter-field :deep(.el-select),
.filter-field :deep(.el-input) {
  width: 100%;
}
.filter-field--keyword {
  grid-column: span 2;
}
.price-range {
  display: flex;
  align-items: center;
  gap: 7px;
}
.price-range :deep(.el-input-number) {
  flex: 1;
  min-width: 0;
}
.price-range :deep(.el-input__inner) {
  text-align: left;
}
.price-range em {
  flex: none;
  color: var(--bc-muted-light);
  font-style: normal;
}
.results-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  margin: 38px 0 22px;
}
.results-head h2 {
  margin: 0;
  font-size: 22px;
  letter-spacing: -0.01em;
}
.results-note {
  margin: 6px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
}
.results-total {
  color: var(--bc-muted);
  font-size: 12px;
  white-space: nowrap;
}
.results-total strong {
  margin-right: 3px;
  color: var(--bc-primary);
  font-family: var(--bc-font-heading);
  font-size: 24px;
}
.results-alert {
  margin-bottom: 22px;
}
.retry-button {
  margin-top: 8px;
}
.listing-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}
.listing-skeleton {
  padding: 10px;
  background: rgba(255, 253, 248, 0.62);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
}
.skeleton-cover {
  aspect-ratio: 3 / 4;
  background: linear-gradient(110deg, #e6e1d7 25%, #f4f0e7 38%, #e6e1d7 55%);
  background-size: 300% 100%;
  border-radius: 14px;
  animation: skeleton-shine 1.5s ease infinite;
}
.skeleton-line {
  height: 12px;
  margin: 15px 5px 0;
  background: #e8e3d9;
  border-radius: 6px;
  animation: skeleton-shine 1.5s ease infinite;
}
.skeleton-line--short {
  width: 36%;
  height: 9px;
  margin-top: 17px;
}
.skeleton-line--medium {
  width: 62%;
}
@keyframes skeleton-shine {
  to {
    background-position: -300% 0;
  }
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 34px;
}
.empty-link {
  margin-left: 16px;
  color: var(--bc-primary);
  font-size: 13px;
  font-weight: 700;
}
.home-note {
  padding: 48px 0 8px;
  background: rgba(255, 253, 248, 0.36);
  border-top: 1px solid var(--bc-border);
}
.note-inner {
  display: grid;
  grid-template-columns: minmax(200px, 0.7fr) minmax(0, 1.8fr);
  gap: 50px;
  padding-bottom: 44px;
}
.note-inner h2 {
  margin: 0;
  font-size: 30px;
}
.note-steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 28px;
  padding: 0;
  margin: 0;
  list-style: none;
}
.note-steps li {
  display: flex;
  gap: 13px;
}
.note-steps li > span {
  flex: none;
  color: var(--bc-accent);
  font-family: Georgia, serif;
  font-size: 15px;
  font-style: italic;
}
.note-steps strong {
  font-family: var(--bc-font-heading);
  font-size: 19px;
}
.note-steps p {
  margin: 8px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.8;
}
@media (max-width: 1100px) {
  .listing-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .hero-inner {
    gap: 30px;
  }
  .book-stack {
    right: -8px;
    transform: scale(0.88);
    transform-origin: top right;
  }
}
@media (max-width: 920px) {
  .hero-inner {
    grid-template-columns: 1fr;
    padding-top: 48px;
    padding-bottom: 34px;
  }
  .hero-stage {
    display: none;
  }
  .hero h1 {
    font-size: clamp(40px, 10vw, 64px);
  }
  .filter-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .note-inner {
    grid-template-columns: 1fr;
    gap: 26px;
  }
}
@media (max-width: 720px) {
  .listing-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }
  .hero-search {
    flex-direction: column;
    align-items: stretch;
    padding: 7px;
  }
  .hero-search .el-button {
    width: 100%;
  }
  .hero-metrics {
    gap: 18px;
  }
  .hero-metrics strong {
    font-size: 24px;
  }
  .hero-links {
    flex-direction: column;
    gap: 10px;
  }
  .browse-heading,
  .filter-top,
  .results-head {
    align-items: flex-start;
    flex-direction: column;
  }
  .filter-panel {
    padding: 18px;
  }
  .filter-grid {
    grid-template-columns: 1fr;
  }
  .filter-field--keyword {
    grid-column: auto;
  }
  .filter-actions {
    width: 100%;
    justify-content: flex-end;
  }
  .note-steps {
    grid-template-columns: 1fr;
    gap: 18px;
  }
}
@media (max-width: 470px) {
  .listing-grid {
    grid-template-columns: 1fr;
  }
  .hero-metrics {
    gap: 12px;
  }
  .hero-metrics i {
    height: 25px;
  }
  .hero-metrics strong {
    font-size: 21px;
  }
  .hero-metrics span {
    font-size: 11px;
  }
  .hero-marquee {
    gap: 12px;
    font-size: 11px;
  }
}
</style>
