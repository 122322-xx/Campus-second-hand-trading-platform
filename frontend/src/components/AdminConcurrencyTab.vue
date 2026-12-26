<template>
  <div class="concurrency-tab">
    <section class="concurrency-hero">
      <div>
        <p class="eyebrow">S21 · CONCURRENCY DEMO</p>
        <h2>两个买家，同时抢同一本教材</h2>
        <p>
          在页面里同时用两个学生账号提交预约。后端 <code>sp_claim_listing</code> 用 <code>SELECT ... FOR UPDATE</code> 锁住挂牌，再校验状态与幂等键。数据库只应让其中一笔成功。
        </p>
        <div class="hero-tags">
          <span>真实登录</span>
          <span>真实订单</span>
          <span>双请求并发</span>
          <span>可一键清理</span>
        </div>
      </div>
      <div class="hero-stamp" aria-hidden="true">
        <small>ONE LISTING</small>
        <strong>1</strong>
        <span>ONE WINNER</span>
      </div>
    </section>

    <div class="concurrency-grid">
      <section class="panel setup-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">SET UP THE RACE</p>
            <h2>选择一条在售挂牌</h2>
          </div>
          <span class="source-pill"><el-icon><Connection /></el-icon>FOR UPDATE</span>
        </div>

        <el-alert
          v-if="!canWrite"
          type="info"
          :closable="false"
          show-icon
          title="审计员只读：并发演示需要管理员账号。下面不会提交任何登录或预约请求。"
        />

        <template v-else>
          <el-select
            v-model="selectedListingId"
            class="listing-select"
            filterable
            remote
            :remote-method="remoteSearchListings"
            :loading="listingLoading"
            :reserve-keyword="false"
            placeholder="搜索书名、课程或 ISBN"
            @change="onListingSelected"
          >
            <el-option
              v-for="listing in listingOptions"
              :key="listing.listing_id"
              :label="listingOptionLabel(listing)"
              :value="listing.listing_id"
            >
              <div class="listing-option">
                <strong>#{{ listing.listing_id }} {{ listing.title }}</strong>
                <span>{{ listing.campus }} · {{ formatMoney(listing.sale_price) }} · 卖家 {{ listing.seller_nickname }}</span>
              </div>
            </el-option>
          </el-select>
          <p v-if="listingError" class="field-error">{{ listingError }}</p>
          <div v-if="selectedListing" class="selected-listing-line">
            <span>{{ selectedListing.title }}</span>
            <small>卖家 {{ selectedListing.seller_nickname }} · {{ selectedListing.campus }}</small>
          </div>

          <div class="account-grid">
            <div class="account-field">
              <label for="buyer-a">买家甲学号</label>
              <el-input id="buyer-a" v-model="buyerA" maxlength="20" placeholder="2026000005" autocomplete="off" />
            </div>
            <div class="account-field">
              <label for="buyer-b">买家乙学号</label>
              <el-input id="buyer-b" v-model="buyerB" maxlength="20" placeholder="2026000006" autocomplete="off" />
            </div>
          </div>
          <div class="account-field password-field">
            <label for="demo-password">合成账号密码</label>
            <el-input
              id="demo-password"
              v-model="password"
              type="password"
              show-password
              maxlength="128"
              placeholder="输入两个合成账号的密码"
              autocomplete="new-password"
            />
          </div>

          <p class="setup-hint">
            默认使用种子数据里的两位买家。密码只保存在本页内存，不写入 localStorage、日志或数据库。统一演示密码见
            <code>data/README.md</code>；如果换成自建账号，请输入对应密码。
          </p>
          <div class="setup-actions">
            <el-button :loading="listingLoading" plain @click="refreshListings">
              <el-icon><Refresh /></el-icon>
              刷新可售挂牌
            </el-button>
            <el-button type="primary" :loading="running" :disabled="!canRun" @click="run">
              {{ running ? '正在同时提交…' : '并发提交两笔预约' }}
            </el-button>
          </div>
          <div v-if="setupError" class="setup-error" role="alert">
            <el-icon><WarningFilled /></el-icon>
            {{ setupError }}
          </div>
          <p class="setup-warning">
            这会真实创建订单并占用挂牌。实验完成后请点右侧「清理演示」取消订单，或者使用上方的「释放超时预约」。
          </p>
        </template>
      </section>

      <section class="panel result-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">RACE RESULT</p>
            <h2>并发结果</h2>
          </div>
          <span v-if="hasRun" class="result-count">2 个请求</span>
        </div>

        <div v-if="!hasRun" class="result-empty">
          <span class="empty-icon"><el-icon><Tickets /></el-icon></span>
          <h3>等待一次并发实验</h3>
          <p>登录两个买家账号，同时提交同一挂牌的预约。结果会显示每个请求的 HTTP 状态、成功订单或失败代码，并读出数据库里的挂牌状态。</p>
          <span class="empty-chip">sp_claim_listing · 同一行锁</span>
        </div>

        <div v-else class="result-content">
          <div class="verdict" :class="`verdict-${verdict.tone}`">
            <span class="verdict-mark"><el-icon><component :is="verdict.icon" /></el-icon></span>
            <div>
              <strong>{{ verdict.label }}</strong>
              <p>{{ verdict.text }}</p>
            </div>
          </div>

          <div class="claim-grid">
            <article
              v-for="claim in claimResults"
              :key="claim.studentNo"
              class="claim-card"
              :class="{ 'is-ok': claim.ok, 'is-fail': !claim.ok }"
            >
              <div class="claim-head">
                <span>{{ claim.label }}</span>
                <small>{{ claim.studentNo }}</small>
              </div>
              <strong>{{ claim.nickname || '—' }}</strong>
              <div v-if="claim.ok" class="claim-outcome">
                <el-icon><CircleCheck /></el-icon>
                预约成功
              </div>
              <div v-else class="claim-outcome">
                <el-icon><WarningFilled /></el-icon>
                {{ claim.code || '请求失败' }}
              </div>
              <p>
                {{ claim.ok ? `订单 #${claim.order.order_id} · 金额 ${formatMoney(claim.order.amount)}` : claim.message }}
              </p>
              <small v-if="claim.ok && claim.cleaned" class="cleaned-label">已取消演示预约</small>
              <small v-else class="claim-note">{{ claim.ok ? '订单保留为待确认' : `HTTP ${claim.status || '—'}` }}</small>
            </article>
          </div>

          <div v-if="cleanupError" class="cleanup-error" role="alert">{{ cleanupError }}</div>

          <div v-if="listingAfter" class="after-box">
            <div>
              <small>实验后挂牌 #{{ listingAfter.listing_id }}</small>
              <strong>{{ listingAfter.title }}</strong>
            </div>
            <StatusPill :label="listingStatusLabel(listingAfter.status)" :tone="LISTING_STATUS_META[listingAfter.status]?.tone" />
          </div>

          <div class="result-actions">
            <el-button
              v-if="hasCleanup"
              type="warning"
              plain
              :loading="cleanupLoading"
              @click="cleanup"
            >
              {{ cleanupLoading ? '正在取消演示预约…' : '清理演示：取消成功订单' }}
            </el-button>
            <el-button v-if="hasCleanup" text @click="refreshListings">刷新挂牌</el-button>
          </div>
          <p class="result-footnote">
            清理动作以成功买家的身份调用取消接口，订单会变成「已取消」并保留历史；页面不会删除订单或审计记录。
          </p>
        </div>
      </section>
    </div>

    <section class="concurrency-flow">
      <div class="flow-heading">
        <p class="eyebrow">WHAT HAPPENS IN MYSQL</p>
        <h2>两道闸门，保证只有一笔预约生效</h2>
      </div>
      <div class="flow-grid">
        <article>
          <span>01</span>
          <strong>行锁排队</strong>
          <p>两个事务同时执行 <code>SELECT ... FOR UPDATE</code> 锁定同一条 listing，后到者等待。</p>
        </article>
        <article>
          <span>02</span>
          <strong>状态复核</strong>
          <p>先提交者在锁内把状态改为 RESERVED；后到者读到新状态后收到 LISTING_NOT_AVAILABLE。</p>
        </article>
        <article>
          <span>03</span>
          <strong>幂等保护</strong>
          <p>同一账号同一 Idempotency-Key 的重试会返回原订单；不同内容复用键返回 IDEMPOTENCY_KEY_CONFLICT。</p>
        </article>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import {
  CircleCheck,
  Connection,
  Refresh,
  Tickets,
  WarningFilled,
} from '@element-plus/icons-vue'
import StatusPill from '@/components/StatusPill.vue'
import http from '@/api/http'
import { getErrorMessage } from '@/api/http'
import { listingApi } from '@/api'
import {
  LISTING_STATUS_META,
  formatMoney,
  listingStatusLabel,
  randomIdempotencyKey,
} from '@/utils/format'

const props = defineProps({
  canWrite: { type: Boolean, default: false },
})

const listingOptions = ref([])
const listingCache = new Map()
const listingLoading = ref(false)
const listingError = ref('')
const selectedListingId = ref(null)
const selectedListing = ref(null)
const buyerA = ref('2026000005')
const buyerB = ref('2026000006')
const password = ref('')
const running = ref(false)
const setupError = ref('')
const claimResults = ref([])
const listingAfter = ref(null)
const cleanupLoading = ref(false)
const cleanupError = ref('')
const hasRun = ref(false)

let searchTimer = null
let searchSequence = 0

const canRun = computed(
  () =>
    props.canWrite &&
    !running.value &&
    Boolean(selectedListing.value) &&
    Boolean(buyerA.value.trim()) &&
    Boolean(buyerB.value.trim()) &&
    Boolean(password.value),
)

const hasCleanup = computed(() => claimResults.value.some((claim) => claim.ok && !claim.cleaned))

const verdict = computed(() => {
  const successCount = claimResults.value.filter((claim) => claim.ok).length
  const failed = claimResults.value.filter((claim) => !claim.ok)
  if (successCount === 1 && failed.length === 1 && failed[0].code === 'LISTING_NOT_AVAILABLE') {
    return {
      tone: 'success',
      icon: CircleCheck,
      label: '一成一败：并发控制生效',
      text: '一笔预约锁定挂牌，另一笔在读锁后看到挂牌已占用。这正是 S21 期望的结果。',
    }
  }
  if (successCount === 1) {
    return {
      tone: 'warning',
      icon: WarningFilled,
      label: '只有一笔成功，但失败原因不是挂牌占用',
      text: `失败那笔返回 ${failed[0]?.code || '未知错误'}。请确认两位买家都不是卖家，且挂牌在提交时仍在售。`,
    }
  }
  if (successCount === 0) {
    return {
      tone: 'warning',
      icon: WarningFilled,
      label: '两笔都没有成功',
      text: '请检查密码、账号状态和挂牌是否仍在售；也可以刷新挂牌后换一本再试。',
    }
  }
  return {
    tone: 'danger',
    icon: WarningFilled,
    label: '两笔都成功：需要检查约束',
    text: '这不符合挂锁抢占的预期。请检查存储过程、订单唯一约束以及是否请求了不同挂牌。',
  }
})

function listingOptionLabel(listing) {
  return `#${listing.listing_id} ${listing.title} · ${listing.campus} · ${formatMoney(listing.sale_price)}`
}

function mergeSelected(options) {
  const list = [...options]
  if (selectedListing.value && !list.some((item) => item.listing_id === selectedListing.value.listing_id)) {
    list.unshift(selectedListing.value)
  }
  return list
}

async function fetchListings(query = '') {
  const sequence = ++searchSequence
  listingLoading.value = true
  listingError.value = ''
  try {
    // Sort by price so the default sample is an ordinary third-party listing rather than
    // the newest item, which in a demo session may have just been published by a buyer.
    const data = await listingApi.list({ q: query.trim(), page_size: 20, sort: 'price_asc' })
    if (sequence !== searchSequence) return
    const items = data.items || []
    items.forEach((item) => listingCache.set(item.listing_id, item))
    listingOptions.value = mergeSelected(items)
    if (!selectedListing.value && items.length) {
      selectedListingId.value = items[0].listing_id
      selectedListing.value = items[0]
    }
  } catch (error) {
    if (sequence !== searchSequence) return
    listingOptions.value = mergeSelected([])
    listingError.value = getErrorMessage(error, '可售挂牌加载失败，请稍后重试')
  } finally {
    if (sequence === searchSequence) listingLoading.value = false
  }
}

function remoteSearchListings(query) {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => fetchListings(query), 260)
}

function onListingSelected(id) {
  selectedListing.value = id ? listingOptions.value.find((item) => item.listing_id === id) || listingCache.get(id) || null : null
}

async function refreshListings() {
  if (listingLoading.value) return
  await fetchListings('')
  cleanupError.value = ''
}

async function loginAs(studentNo) {
  return http.post('auth/login', { student_no: studentNo.trim(), password: password.value })
}

function claimOrder(session, listingId, idempotencyKey) {
  return http.post(
    'orders',
    { listing_id: listingId },
    {
      headers: {
        Authorization: `Bearer ${session.access_token}`,
        'Idempotency-Key': idempotencyKey,
      },
    },
  )
}

async function run() {
  if (!canRun.value) return
  setupError.value = ''
  cleanupError.value = ''
  hasRun.value = false
  claimResults.value = []
  listingAfter.value = null
  const studentA = buyerA.value.trim()
  const studentB = buyerB.value.trim()
  if (studentA === studentB) {
    setupError.value = '两个买家账号不能是同一个学号'
    return
  }
  if (!selectedListing.value) {
    setupError.value = '请先选择一本在售挂牌'
    return
  }
  running.value = true
  try {
    const loginResults = await Promise.allSettled([loginAs(studentA), loginAs(studentB)])
    const failedLoginIndex = loginResults.findIndex((item) => item.status === 'rejected')
    if (failedLoginIndex !== -1) {
      const label = failedLoginIndex === 0 ? '买家甲' : '买家乙'
      throw new Error(`${label}登录失败：${getErrorMessage(loginResults[failedLoginIndex].reason, '学号或密码错误')}`)
    }
    const sessions = loginResults.map((item) => item.value)
    const listingId = selectedListing.value.listing_id
    const fresh = await listingApi.detail(listingId)
    if (fresh.status !== 'AVAILABLE') {
      setupError.value = '这本挂牌已不在售，请刷新后选择另一本教材'
      await refreshListings()
      return
    }
    if (sessions.some((session) => session.user?.nickname === fresh.seller_nickname)) {
      setupError.value = '两个演示账号中有一位是这本挂牌的卖家，请换一本挂牌再试'
      return
    }

    const keys = [randomIdempotencyKey(), randomIdempotencyKey()]
    const claims = await Promise.allSettled([
      claimOrder(sessions[0], listingId, keys[0]),
      claimOrder(sessions[1], listingId, keys[1]),
    ])
    const labels = ['买家甲', '买家乙']
    const studentNos = [studentA, studentB]
    claimResults.value = claims.map((outcome, index) => {
      if (outcome.status === 'fulfilled') {
        return {
          label: labels[index],
          studentNo: studentNos[index],
          nickname: sessions[index].user?.nickname || '—',
          ok: true,
          order: outcome.value,
          token: sessions[index].access_token,
          code: null,
          message: '预约成功',
          status: 200,
          cleaned: false,
        }
      }
      return {
        label: labels[index],
        studentNo: studentNos[index],
        nickname: sessions[index].user?.nickname || '—',
        ok: false,
        order: null,
        token: null,
        code: outcome.reason?.code || 'REQUEST_FAILED',
        message: getErrorMessage(outcome.reason, '请求失败'),
        status: outcome.reason?.status,
        cleaned: false,
      }
    })
    hasRun.value = true
    try {
      listingAfter.value = await listingApi.detail(listingId)
    } catch {
      listingAfter.value = null
    }
  } catch (error) {
    setupError.value = getErrorMessage(error, '并发演示失败，请稍后重试')
  } finally {
    running.value = false
  }
}

async function cleanup() {
  const successes = claimResults.value.filter((claim) => claim.ok && !claim.cleaned)
  if (!successes.length || cleanupLoading.value) return
  cleanupLoading.value = true
  cleanupError.value = ''
  try {
    await Promise.all(
      successes.map((claim) =>
        http.post(
          `orders/${claim.order.order_id}/status`,
          { action: 'CANCEL' },
          { headers: { Authorization: `Bearer ${claim.token}` } },
        ),
      ),
    )
    successes.forEach((claim) => {
      claim.cleaned = true
      claim.token = null
    })
    if (selectedListing.value) {
      listingAfter.value = await listingApi.detail(selectedListing.value.listing_id).catch(() => listingAfter.value)
    }
    setupError.value = ''
    await refreshListings()
  } catch (error) {
    cleanupError.value = getErrorMessage(error, '清理演示预约失败，请稍后重试')
  } finally {
    cleanupLoading.value = false
  }
}

onMounted(() => {
  fetchListings('')
})

onBeforeUnmount(() => {
  window.clearTimeout(searchTimer)
  password.value = ''
  claimResults.value.forEach((claim) => {
    claim.token = null
  })
})
</script>

<style scoped>
.concurrency-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 30px;
  padding: 27px 30px;
  margin-bottom: 20px;
  color: #fff8ec;
  background:
    radial-gradient(400px 220px at 92% 0%, rgba(214, 154, 78, 0.26), transparent 70%),
    linear-gradient(108deg, #1b5143, #12362e);
  border-radius: var(--bc-radius-md);
}
.concurrency-hero > div:first-child {
  max-width: 760px;
}
.concurrency-hero .eyebrow {
  margin-bottom: 4px;
  color: #dcb174;
}
.concurrency-hero h2 {
  margin: 0;
  color: #fff8ec;
  font-size: 29px;
}
.concurrency-hero p:not(.eyebrow) {
  margin: 10px 0 0;
  color: rgba(255, 248, 236, 0.67);
  font-size: 12px;
  line-height: 1.8;
}
.concurrency-hero code {
  color: #f0d09b;
  font-family: Consolas, monospace;
  font-size: 11px;
  background: rgba(255, 248, 236, 0.08);
  border-radius: 4px;
  padding: 2px 4px;
}
.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 17px;
}
.hero-tags span {
  padding: 4px 8px;
  color: rgba(255, 248, 236, 0.7);
  font-size: 10px;
  background: rgba(255, 248, 236, 0.07);
  border: 1px solid rgba(255, 248, 236, 0.13);
  border-radius: 999px;
}
.hero-stamp {
  display: flex;
  flex: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 112px;
  height: 112px;
  color: #e4bd82;
  border: 1px solid rgba(228, 189, 130, 0.4);
  border-radius: 50%;
  transform: rotate(-8deg);
}
.hero-stamp small,
.hero-stamp span {
  font-family: 'Segoe UI', sans-serif;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.12em;
}
.hero-stamp strong {
  font-family: var(--bc-font-heading);
  font-size: 38px;
  line-height: 1;
}
.concurrency-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  align-items: start;
  gap: 20px;
}
.setup-panel,
.result-panel {
  min-width: 0;
  padding: 24px 26px 20px;
}
.result-panel {
  min-height: 435px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 17px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 21px;
}
.result-count {
  color: var(--bc-muted-light);
  font-size: 10.5px;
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
  font-size: 12.5px;
}
.listing-option span {
  color: var(--bc-muted);
  font-size: 10.5px;
}
.field-error {
  margin: 6px 0 0;
  color: var(--bc-danger);
  font-size: 11px;
}
.selected-listing-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  margin-top: 11px;
  background: var(--bc-primary-soft);
  border-radius: 9px;
}
.selected-listing-line span {
  overflow: hidden;
  font-size: 11.5px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.selected-listing-line small {
  flex: none;
  color: var(--bc-muted);
  font-size: 10px;
}
.account-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 17px;
}
.account-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.account-field label {
  color: var(--bc-ink-soft);
  font-size: 11px;
  font-weight: 600;
}
.password-field {
  margin-top: 14px;
}
.setup-hint {
  margin: 14px 0 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.setup-hint code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
.setup-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 17px;
}
.setup-actions .el-button + .el-button {
  margin-left: 0;
}
.setup-error {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 10px 12px;
  margin-top: 14px;
  color: var(--bc-danger);
  font-size: 11px;
  line-height: 1.65;
  background: #faecea;
  border-radius: 9px;
}
.setup-error .el-icon {
  flex: none;
  margin-top: 2px;
}
.setup-warning {
  margin: 14px 0 0;
  padding-top: 12px;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.7;
  border-top: 1px solid var(--bc-border);
}
.result-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 315px;
  padding: 20px;
  text-align: center;
}
.empty-icon {
  display: inline-grid;
  place-items: center;
  width: 58px;
  height: 58px;
  color: var(--bc-primary);
  font-size: 25px;
  background: var(--bc-primary-soft);
  border-radius: 50% 50% 18px 50%;
}
.result-empty h3 {
  margin: 17px 0 0;
  font-size: 21px;
}
.result-empty p {
  max-width: 400px;
  margin: 9px 0 0;
  color: var(--bc-muted);
  font-size: 11.5px;
  line-height: 1.8;
}
.empty-chip {
  padding: 5px 9px;
  margin-top: 14px;
  color: var(--bc-muted-light);
  font-family: Consolas, monospace;
  font-size: 10px;
  background: rgba(31, 42, 36, 0.045);
  border-radius: 6px;
}
.verdict {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 13px 14px;
  border-radius: 11px;
}
.verdict-success {
  color: #1e6146;
  background: #e7f3eb;
}
.verdict-warning {
  color: #825810;
  background: var(--bc-accent-soft);
}
.verdict-danger {
  color: #94433d;
  background: #fae9e7;
}
.verdict-mark {
  flex: none;
  margin-top: 1px;
  font-size: 18px;
}
.verdict div {
  flex: 1;
}
.verdict strong {
  font-size: 12.5px;
}
.verdict p {
  margin: 4px 0 0;
  font-size: 10.5px;
  line-height: 1.65;
  opacity: 0.85;
}
.claim-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 11px;
  margin-top: 14px;
}
.claim-card {
  padding: 13px 14px;
  border: 1px solid var(--bc-border);
  border-radius: 11px;
}
.claim-card.is-ok {
  background: rgba(230, 243, 235, 0.56);
  border-color: rgba(31, 111, 92, 0.18);
}
.claim-card.is-fail {
  background: rgba(250, 236, 234, 0.48);
  border-color: rgba(188, 92, 84, 0.16);
}
.claim-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  color: var(--bc-muted);
  font-size: 10px;
}
.claim-head small {
  font-family: Consolas, monospace;
  font-size: 9px;
}
.claim-card > strong {
  display: block;
  margin-top: 7px;
  font-family: var(--bc-font-heading);
  font-size: 18px;
}
.claim-outcome {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 8px;
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
}
.claim-card.is-fail .claim-outcome {
  color: #a14a43;
}
.claim-card p {
  min-height: 32px;
  margin: 6px 0 0;
  color: var(--bc-muted);
  font-size: 10px;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.cleaned-label,
.claim-note {
  display: block;
  margin-top: 8px;
  color: var(--bc-muted-light);
  font-size: 9.5px;
}
.cleaned-label {
  color: var(--bc-primary);
}
.cleanup-error {
  padding: 9px 11px;
  margin-top: 12px;
  color: var(--bc-danger);
  font-size: 10.5px;
  background: #faecea;
  border-radius: 8px;
}
.after-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  padding: 12px 13px;
  margin-top: 14px;
  background: rgba(31, 42, 36, 0.03);
  border-radius: 10px;
}
.after-box div {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.after-box small {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.after-box strong {
  overflow: hidden;
  font-size: 11.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.result-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 17px;
}
.result-actions .el-button + .el-button {
  margin-left: 0;
}
.result-footnote {
  margin: 13px 0 0;
  color: var(--bc-muted-light);
  font-size: 10px;
  line-height: 1.65;
}
.concurrency-flow {
  padding-top: 35px;
}
.flow-heading h2 {
  margin: 4px 0 0;
  font-size: 24px;
}
.flow-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
  margin-top: 17px;
}
.flow-grid article {
  padding-top: 14px;
  border-top: 1px solid var(--bc-border);
}
.flow-grid article > span {
  color: var(--bc-accent);
  font-family: Georgia, serif;
  font-size: 12px;
  font-style: italic;
}
.flow-grid strong {
  display: block;
  margin-top: 6px;
  font-family: var(--bc-font-heading);
  font-size: 17px;
}
.flow-grid p {
  margin: 6px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.flow-grid code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10px;
}
@media (max-width: 980px) {
  .concurrency-grid {
    grid-template-columns: 1fr;
  }
  .hero-stamp {
    display: none;
  }
  .concurrency-flow {
    padding-top: 28px;
  }
  .flow-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 600px) {
  .concurrency-hero {
    padding: 22px;
  }
  .setup-panel,
  .result-panel {
    padding: 19px;
  }
  .panel-heading {
    flex-direction: column;
  }
  .account-grid,
  .claim-grid {
    grid-template-columns: 1fr;
  }
  .selected-listing-line {
    align-items: flex-start;
    flex-direction: column;
    gap: 3px;
  }
  .selected-listing-line small {
    flex: none;
  }
}
</style>
