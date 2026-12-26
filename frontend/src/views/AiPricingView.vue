<template>
  <div class="ai-page">
    <div class="container">
      <PageHeader
        eyebrow="AI PRICE ASSISTANT"
        title="先看样本，再想售价"
        description="选择一本在售教材，让 AI 读取同 ISBN / 课程 / 分类的成交与挂牌样本，给出建议区间、理由和置信度。建议不会自动改价。"
      >
        <template #actions>
          <router-link class="header-link" to="/insights">先看成交基线</router-link>
        </template>
      </PageHeader>

      <div class="ai-grid">
        <section class="panel picker-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">PICK A BOOK</p>
              <h2>选择要估价的教材</h2>
            </div>
            <span class="source-pill"><el-icon><MagicStick /></el-icon>AI</span>
          </div>
          <p class="panel-desc">可以搜索书名、作者、课程或 ISBN。样本来自公开挂牌与已完成订单。</p>
          <el-select
            v-model="selectedListingId"
            class="listing-select"
            filterable
            remote
            clearable
            :remote-method="remoteSearchListings"
            :loading="listingLoading"
            :reserve-keyword="false"
            placeholder="搜索书名、作者、课程或 ISBN"
            @change="onListingSelected"
          >
            <el-option
              v-for="listing in listingOptions"
              :key="listing.listing_id"
              :label="listingOptionLabel(listing)"
              :value="listing.listing_id"
            >
              <div class="listing-option">
                <strong>{{ listing.title }}</strong>
                <span>{{ listing.course_code }} · {{ listing.campus }} · {{ formatMoney(listing.sale_price) }}</span>
              </div>
            </el-option>
          </el-select>
          <p v-if="listingError" class="field-error">{{ listingError }}</p>

          <div v-if="selectedListing" class="selected-listing">
            <div class="selected-cover">
              <BookCover
                :title="selectedListing.title"
                :author="selectedListing.author"
                :cover-url="selectedListing.cover_url"
                size="sm"
              />
            </div>
            <div class="selected-copy">
              <p class="selected-course">{{ selectedListing.course_code }} · {{ selectedListing.course_name }}</p>
              <h3>{{ selectedListing.title }}</h3>
              <p class="selected-author">{{ selectedListing.author }}</p>
              <div class="selected-tags">
                <span class="condition-pill" :class="`cond-${conditionTone(selectedListing.condition_grade)}`">
                  {{ conditionLabel(selectedListing.condition_grade) }}
                </span>
                <span>{{ selectedListing.campus }}</span>
                <span>当前标价 {{ formatMoney(selectedListing.sale_price) }}</span>
              </div>
            </div>
          </div>
          <div v-else-if="!listingLoading" class="selected-empty">
            <el-icon><Search /></el-icon>
            <span>还没有选择教材。搜索一本已发布的教材开始估价。</span>
          </div>

          <el-button
            type="primary"
            size="large"
            class="estimate-button"
            :loading="estimating"
            :disabled="!selectedListing || estimating"
            @click="estimate"
          >
            <el-icon v-if="!estimating"><MagicStick /></el-icon>
            {{ estimating ? '正在读取样本并生成建议…' : '生成估价建议' }}
          </el-button>
          <p class="privacy-note">
            <el-icon><Lock /></el-icon>
            只向模型发送脱敏书目、成色和聚合统计，不发送学号、手机号或完整个人信息。结果会写入 AI 留痕表。
          </p>
        </section>

        <section class="panel result-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">SUGGESTION</p>
              <h2>估价结果</h2>
            </div>
            <span v-if="result" class="result-mode" :class="{ 'is-fallback': result.fallback }">
              {{ modeLabel }}
            </span>
          </div>

          <div v-if="estimating" class="result-skeleton" aria-label="正在估价">
            <div class="skeleton-line skeleton-line--short"></div>
            <div class="skeleton-line skeleton-line--price"></div>
            <div class="skeleton-line"></div>
            <div class="skeleton-line skeleton-line--medium"></div>
            <div class="skeleton-reasons"></div>
          </div>

          <el-alert
            v-else-if="resultError"
            type="error"
            :closable="false"
            show-icon
            :title="resultError"
          >
            <template #default>
              <el-button class="retry-button" plain size="small" @click="estimate">再试一次</el-button>
            </template>
          </el-alert>

          <div v-else-if="result" class="result-content">
            <div class="price-range">
              <div class="price-end">
                <span>建议低价</span>
                <strong>{{ formatMoney(result.low) }}</strong>
              </div>
              <div class="price-suggested">
                <span>建议售价</span>
                <strong>{{ formatMoney(result.suggested) }}</strong>
              </div>
              <div class="price-end price-end--right">
                <span>建议高价</span>
                <strong>{{ formatMoney(result.high) }}</strong>
              </div>
            </div>
            <p class="range-note">
              参考区间 {{ formatMoney(result.low) }} — {{ formatMoney(result.high) }} · 挂牌原价
              {{ formatMoney(selectedListing?.original_price) }}
            </p>

            <div v-if="result.fallback" class="fallback-note">
              <el-icon><WarningFilled /></el-icon>
              <span>{{ result.fallback_reason || '模型不可用，已使用规则估价回退。' }}</span>
            </div>

            <div class="confidence-row">
              <div>
                <span>置信度</span>
                <strong>{{ confidencePercent }}%</strong>
              </div>
              <div class="confidence-track" aria-hidden="true">
                <span :style="{ width: `${confidencePercent}%` }"></span>
              </div>
            </div>

            <ul class="reason-list">
              <li v-for="(reason, index) in result.reasons" :key="index">{{ reason }}</li>
            </ul>

            <div class="sample-card">
              <div class="sample-head">
                <div>
                  <p class="eyebrow">SAMPLE BASIS</p>
                  <h3>{{ basisLabel }}</h3>
                </div>
                <span class="sample-count">{{ formatNumber(result.samples?.count) }} 条样本</span>
              </div>
              <div class="sample-grid">
                <div>
                  <span>中位数</span>
                  <strong>{{ formatMoney(result.samples?.median) }}</strong>
                </div>
                <div>
                  <span>四分位区间</span>
                  <strong>{{ formatMoney(result.samples?.q1) }} — {{ formatMoney(result.samples?.q3) }}</strong>
                </div>
                <div>
                  <span>样本均价</span>
                  <strong>{{ formatMoney(result.samples?.average) }}</strong>
                </div>
                <div>
                  <span>最低 / 最高</span>
                  <strong>{{ formatMoney(result.samples?.min) }} / {{ formatMoney(result.samples?.max) }}</strong>
                </div>
              </div>
            </div>

            <div class="result-meta">
              <span>留痕 #{{ result.advice_id }}</span>
              <span>{{ result.model_name }}</span>
              <span>提示词 {{ result.prompt_version }}</span>
              <span>{{ result.latency_ms }} ms</span>
            </div>
            <p class="result-disclaimer">
              建议只供参考，最终售价由卖家确认；系统不会自动修改挂牌、订单或成交金额。
            </p>
          </div>

          <div v-else class="result-empty">
            <span class="result-empty-icon"><el-icon><MagicStick /></el-icon></span>
            <h3>让数据先开口</h3>
            <p>选择左边的教材并点击「生成估价建议」，这里会展示建议区间、理由、置信度和样本依据。</p>
            <span class="result-empty-chip">AI_MODE = mock / real</span>
          </div>
        </section>
      </div>

      <section class="ai-steps">
        <div>
          <p class="eyebrow">HOW IT WORKS</p>
          <h2>不是猜价，是从交易样本里找依据</h2>
        </div>
        <ol>
          <li>
            <span>01</span>
            <strong>数据库取样本</strong>
            <p>优先同 ISBN + 同成色近 180 天，样本不足时回退到课程或分类。</p>
          </li>
          <li>
            <span>02</span>
            <strong>聚合 + 模型</strong>
            <p>计算中位数、四分位区间、均值和极值；mock 用规则，real 调用 DeepSeek 或兼容接口。</p>
          </li>
          <li>
            <span>03</span>
            <strong>校验 + 留痕</strong>
            <p>输出经过服务端校验，记录模型、提示词版本、输入摘要、输出 JSON 和耗时。</p>
          </li>
        </ol>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  Lock,
  MagicStick,
  Search,
  WarningFilled,
} from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import PageHeader from '@/components/PageHeader.vue'
import { aiApi, listingApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import {
  conditionLabel,
  conditionTone,
  formatMoney,
  formatNumber,
} from '@/utils/format'

const route = useRoute()

const listingOptions = ref([])
const listingCache = new Map()
const listingLoading = ref(false)
const listingError = ref('')
const selectedListingId = ref(null)
const selectedListing = ref(null)
const result = ref(null)
const resultError = ref('')
const estimating = ref(false)

let listingTimer = null
let listingSequence = 0

const basisLabels = {
  isbn_condition: '同 ISBN · 同成色',
  course_condition: '同课程 · 同成色',
  category_condition: '同分类 · 同成色',
  course_all_conditions: '同课程 · 全部成色',
  category_all_conditions: '同分类 · 全部成色',
  listing_only: '仅基于当前挂牌',
}

const basisLabel = computed(() => basisLabels[result.value?.samples?.basis] || '近 180 天公开样本')
const modeLabel = computed(() => {
  if (!result.value) return ''
  if (result.value.mode === 'real') {
    if (result.value.fallback) return '真实模型 · 已回退'
    return result.value.provider === 'deepseek' ? 'DeepSeek 在线模型' : '真实模型'
  }
  return 'Mock 模式'
})
const confidencePercent = computed(() => {
  const value = Number(result.value?.confidence)
  if (!Number.isFinite(value)) return 0
  return Math.round(Math.max(0, Math.min(1, value)) * 100)
})

function listingOptionLabel(listing) {
  return `${listing.title} · ${listing.course_code} · ${formatMoney(listing.sale_price)}`
}

function remember(listing) {
  if (listing?.listing_id) listingCache.set(listing.listing_id, listing)
}

function mergeSelected(options) {
  const list = [...options]
  if (selectedListing.value && !list.some((item) => item.listing_id === selectedListing.value.listing_id)) {
    list.unshift(selectedListing.value)
  }
  return list
}

async function fetchListings(query = '') {
  const sequence = ++listingSequence
  listingLoading.value = true
  listingError.value = ''
  try {
    const data = await listingApi.list({ q: query.trim(), page_size: 20, sort: 'latest' })
    if (sequence !== listingSequence) return
    const items = data.items || []
    items.forEach(remember)
    listingOptions.value = mergeSelected(items)
    if (!selectedListing.value && items.length) {
      selectedListingId.value = items[0].listing_id
      selectedListing.value = items[0]
    }
  } catch (error) {
    if (sequence !== listingSequence) return
    listingOptions.value = mergeSelected([])
    listingError.value = getErrorMessage(error, '在售教材加载失败，请稍后重试')
  } finally {
    if (sequence === listingSequence) listingLoading.value = false
  }
}

function remoteSearchListings(query) {
  window.clearTimeout(listingTimer)
  listingTimer = window.setTimeout(() => fetchListings(query), 260)
}

function onListingSelected(id) {
  result.value = null
  resultError.value = ''
  selectedListing.value = id ? listingOptions.value.find((item) => item.listing_id === id) || listingCache.get(id) || null : null
}

async function estimate() {
  if (!selectedListing.value || estimating.value) return
  estimating.value = true
  resultError.value = ''
  result.value = null
  try {
    result.value = await aiApi.priceAdvice(selectedListing.value.listing_id)
  } catch (error) {
    resultError.value = getErrorMessage(error, '估价失败，请稍后重试')
  } finally {
    estimating.value = false
  }
}

async function applyInitialListing() {
  const raw = route.query.listing_id
  const listingId = Number(Array.isArray(raw) ? raw[0] : raw)
  if (!Number.isInteger(listingId) || listingId <= 0) return
  try {
    const listing = await listingApi.detail(listingId)
    remember(listing)
    selectedListingId.value = listingId
    selectedListing.value = listing
    listingOptions.value = mergeSelected(listingOptions.value)
    await estimate()
  } catch {
    // The normal picker remains usable if a linked listing no longer exists.
  }
}

onMounted(async () => {
  await fetchListings('')
  await applyInitialListing()
})

onBeforeUnmount(() => {
  window.clearTimeout(listingTimer)
})
</script>

<style scoped>
.ai-page {
  padding: 44px 0 78px;
}
.header-link {
  display: inline-flex;
  padding: 10px 15px;
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
  border: 1px solid rgba(31, 111, 92, 0.19);
  border-radius: 999px;
  background: rgba(255, 253, 248, 0.6);
}
.ai-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.83fr) minmax(0, 1.17fr);
  align-items: start;
  gap: 22px;
}
.picker-panel,
.result-panel {
  min-width: 0;
  padding: 24px 26px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 12px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 22px;
}
.panel-desc {
  margin: 0 0 16px;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.75;
}
.listing-select {
  width: 100%;
}
.listing-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.4;
}
.listing-option strong {
  font-size: 13px;
}
.listing-option span {
  color: var(--bc-muted);
  font-size: 11px;
}
.field-error {
  margin: 6px 0 0;
  color: var(--bc-danger);
  font-size: 12px;
}
.selected-listing {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-top: 19px;
  padding: 13px;
  background: rgba(230, 241, 236, 0.5);
  border: 1px solid rgba(31, 111, 92, 0.13);
  border-radius: 14px;
}
.selected-cover {
  flex: none;
  width: 82px;
}
.selected-copy {
  min-width: 0;
}
.selected-course {
  margin: 0;
  color: var(--bc-primary);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.selected-copy h3 {
  margin: 5px 0 0;
  overflow: hidden;
  font-size: 18px;
  line-height: 1.35;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.selected-author {
  margin: 4px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
}
.selected-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 9px;
  margin-top: 9px;
  color: var(--bc-muted);
  font-size: 10px;
}
.condition-pill {
  padding: 3px 7px;
  font-weight: 700;
  border-radius: 999px;
}
.cond-new {
  color: #1e6b4c;
  background: #dff0e5;
}
.cond-like-new {
  color: #2d657d;
  background: #e3eef3;
}
.cond-good {
  color: #83600f;
  background: #f5ebd4;
}
.cond-fair {
  color: #8b5a37;
  background: #f3e8de;
}
.cond-poor {
  color: #86504e;
  background: #f4e3e1;
}
.selected-empty {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 23px 14px;
  margin-top: 19px;
  color: var(--bc-muted);
  font-size: 12px;
  background: rgba(31, 42, 36, 0.025);
  border: 1px dashed rgba(31, 42, 36, 0.16);
  border-radius: 13px;
}
.selected-empty .el-icon {
  color: var(--bc-primary);
}
.estimate-button {
  width: 100%;
  margin-top: 20px;
  letter-spacing: 0.05em;
}
.privacy-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  margin: 15px 0 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  line-height: 1.75;
}
.privacy-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-primary);
}
.result-panel {
  min-height: 478px;
}
.result-mode {
  flex: none;
  padding: 5px 9px;
  color: var(--bc-primary-deep);
  font-size: 10px;
  font-weight: 700;
  background: var(--bc-primary-soft);
  border-radius: 999px;
}
.result-mode.is-fallback {
  color: #8a5b15;
  background: var(--bc-accent-soft);
}
.result-content {
  animation: result-in 0.3s ease both;
}
@keyframes result-in {
  from {
    opacity: 0;
    transform: translateY(5px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.price-range {
  display: grid;
  grid-template-columns: 1fr 1.08fr 1fr;
  align-items: stretch;
  gap: 10px;
  margin-top: 19px;
}
.price-end,
.price-suggested {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 6px;
  padding: 16px 17px;
  border-radius: 14px;
}
.price-end {
  background: rgba(31, 42, 36, 0.035);
}
.price-end--right {
  text-align: right;
}
.price-suggested {
  color: #fff8ec;
  background:
    radial-gradient(circle at 100% 0%, rgba(214, 154, 78, 0.24), transparent 60%),
    var(--bc-primary-deep);
  box-shadow: 0 14px 28px rgba(20, 75, 63, 0.18);
}
.price-end span,
.price-suggested span {
  font-size: 11px;
  opacity: 0.72;
}
.price-end strong {
  color: var(--bc-ink-soft);
  font-family: var(--bc-font-heading);
  font-size: 24px;
  line-height: 1.1;
}
.price-suggested strong {
  font-family: var(--bc-font-heading);
  font-size: 34px;
  line-height: 1.05;
}
.range-note {
  margin: 10px 0 0;
  color: var(--bc-muted-light);
  font-size: 10px;
  text-align: center;
}
.fallback-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 10px 12px;
  margin-top: 14px;
  color: #8c6117;
  font-size: 11px;
  line-height: 1.65;
  background: var(--bc-accent-soft);
  border-radius: 10px;
}
.fallback-note .el-icon {
  flex: none;
  margin-top: 2px;
}
.confidence-row {
  margin-top: 19px;
}
.confidence-row > div:first-child {
  display: flex;
  justify-content: space-between;
  color: var(--bc-muted);
  font-size: 11px;
}
.confidence-row strong {
  color: var(--bc-primary-deep);
}
.confidence-track {
  height: 6px;
  margin-top: 8px;
  overflow: hidden;
  background: rgba(31, 111, 92, 0.11);
  border-radius: 999px;
}
.confidence-track span {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, #7fb7a7, var(--bc-primary));
  border-radius: inherit;
  transition: width 0.4s ease;
}
.reason-list {
  padding: 0;
  margin: 20px 0 0;
  list-style: none;
}
.reason-list li {
  position: relative;
  padding: 0 0 0 17px;
  margin-bottom: 8px;
  color: var(--bc-ink-soft);
  font-size: 12px;
  line-height: 1.75;
}
.reason-list li::before {
  content: '';
  position: absolute;
  top: 8px;
  left: 0;
  width: 6px;
  height: 6px;
  background: var(--bc-accent);
  border-radius: 50%;
}
.sample-card {
  padding: 16px 17px;
  margin-top: 21px;
  background: rgba(31, 42, 36, 0.027);
  border-radius: 14px;
}
.sample-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--bc-border);
}
.sample-head .eyebrow {
  margin-bottom: 4px;
  font-size: 10px;
}
.sample-head h3 {
  margin: 0;
  font-size: 16px;
}
.sample-count {
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}
.sample-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 13px 20px;
  padding-top: 14px;
}
.sample-grid div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.sample-grid span {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.sample-grid strong {
  color: var(--bc-ink-soft);
  font-size: 12px;
}
.result-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px 15px;
  margin-top: 16px;
  color: var(--bc-muted-light);
  font-size: 10px;
}
.result-disclaimer {
  margin: 13px 0 0;
  color: var(--bc-muted-light);
  font-size: 10px;
  line-height: 1.65;
}
.result-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 345px;
  padding: 34px 25px;
  text-align: center;
}
.result-empty-icon {
  display: inline-grid;
  place-items: center;
  width: 68px;
  height: 68px;
  color: var(--bc-primary);
  font-size: 29px;
  background: var(--bc-primary-soft);
  border-radius: 50% 50% 50% 18px;
  transform: rotate(-4deg);
}
.result-empty h3 {
  margin: 20px 0 0;
  font-size: 23px;
}
.result-empty p {
  max-width: 370px;
  margin: 11px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.85;
}
.result-empty-chip {
  padding: 5px 9px;
  margin-top: 16px;
  color: var(--bc-muted-light);
  font-family: Consolas, monospace;
  font-size: 10px;
  background: rgba(31, 42, 36, 0.045);
  border-radius: 6px;
}
.result-skeleton {
  padding-top: 20px;
}
.skeleton-line {
  height: 14px;
  margin-bottom: 15px;
  background: #e9e4da;
  border-radius: 6px;
  animation: ai-load 1.4s ease infinite;
}
.skeleton-line--short {
  width: 28%;
  height: 10px;
}
.skeleton-line--price {
  width: 72%;
  height: 82px;
  margin-top: 13px;
}
.skeleton-line--medium {
  width: 58%;
}
.skeleton-reasons {
  height: 160px;
  margin-top: 22px;
  background: #efebe2;
  border-radius: 14px;
  animation: ai-load 1.4s ease infinite;
}
@keyframes ai-load {
  50% {
    opacity: 0.56;
  }
}
.retry-button {
  margin-top: 8px;
}
.ai-steps {
  display: grid;
  grid-template-columns: minmax(220px, 0.7fr) minmax(0, 1.8fr);
  gap: 46px;
  padding: 45px 4px 0;
}
.ai-steps h2 {
  margin: 0;
  font-size: 29px;
  line-height: 1.3;
}
.ai-steps ol {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 24px;
  padding: 0;
  margin: 8px 0 0;
  list-style: none;
}
.ai-steps li {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.ai-steps li > span {
  color: var(--bc-accent);
  font-family: Georgia, serif;
  font-size: 15px;
  font-style: italic;
}
.ai-steps strong {
  font-family: var(--bc-font-heading);
  font-size: 17px;
}
.ai-steps p {
  margin: 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.8;
}
@media (max-width: 940px) {
  .ai-grid {
    grid-template-columns: 1fr;
  }
  .result-panel {
    min-height: 0;
  }
  .ai-steps {
    grid-template-columns: 1fr;
    gap: 22px;
  }
  .ai-steps ol {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 680px) {
  .ai-page {
    padding-top: 30px;
  }
  .picker-panel,
  .result-panel {
    padding: 19px;
  }
  .price-range {
    grid-template-columns: 1fr 1fr;
  }
  .price-suggested {
    grid-column: 1 / -1;
    grid-row: 1;
  }
  .price-end--right {
    text-align: right;
  }
  .ai-steps ol {
    grid-template-columns: 1fr;
  }
}
</style>
