<template>
  <div class="insights-page">
    <div class="container">
      <PageHeader
        eyebrow="S3 · S6 · DATA IN VIEW"
        title="数据洞察：一本书的价格从哪里来"
        description="这一页的每个数字都实时来自 FastAPI 查询 MySQL 视图，不是前端写死的数据。查看成交样本、课程均价和每门课最低三条在售教材。"
      >
        <template #actions>
          <router-link class="header-link" to="/">去搜索教材</router-link>
          <router-link class="header-link header-link--primary" to="/ai">AI 估价</router-link>
        </template>
      </PageHeader>

      <div v-if="loadError" class="load-alert">
        <el-alert type="warning" :closable="false" show-icon :title="loadError" />
        <el-button plain size="small" @click="loadAll">重新加载</el-button>
      </div>

      <section class="insight-metrics" aria-label="数据概览">
        <article v-for="metric in metrics" :key="metric.label" class="metric-card">
          <span class="metric-icon"><el-icon><component :is="metric.icon" /></el-icon></span>
          <div>
            <strong>{{ loading ? '—' : metric.value }}</strong>
            <span>{{ metric.label }}</span>
          </div>
          <small>{{ metric.note }}</small>
        </article>
      </section>

      <section class="method-grid">
        <article class="method-card panel">
          <div class="method-heading">
            <div>
              <p class="eyebrow">S3 · QUERY TOOLBOX</p>
              <h2>六种查询能力，连接一条数据链路</h2>
            </div>
            <span class="source-pill"><el-icon><DataAnalysis /></el-icon>S3</span>
          </div>
          <div class="method-list">
            <div v-for="item in queryShowcase" :key="item.tag" class="method-item">
              <span class="method-tag">{{ item.tag }}</span>
              <strong>{{ item.title }}</strong>
              <p>{{ item.description }}</p>
            </div>
          </div>
        </article>
        <article class="method-card panel">
          <div class="method-heading">
            <div>
              <p class="eyebrow">S6 · VIEWS IN ACTION</p>
              <h2>页面直接查询的四个视图</h2>
            </div>
            <span class="source-pill"><el-icon><View /></el-icon>S6</span>
          </div>
          <div class="view-list">
            <div v-for="view in viewShowcase" :key="view.name" class="view-item">
              <code>{{ view.name }}</code>
              <div>
                <strong>{{ view.title }}</strong>
                <p>{{ view.description }}</p>
              </div>
            </div>
          </div>
        </article>
      </section>

      <div class="chart-grid">
        <section class="panel chart-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">PRICE BY CONDITION</p>
              <h2>不同成色，成交均价差多少</h2>
            </div>
            <div class="panel-actions">
              <el-select v-model="selectedCourseId" class="course-select" placeholder="选择课程" aria-label="选择课程">
                <el-option
                  v-for="course in priceCourseOptions"
                  :key="course.course_id"
                  :label="course.course_name"
                  :value="course.course_id"
                />
              </el-select>
            </div>
          </div>
          <p class="panel-desc">
            <span class="source-pill">v_course_price_stats</span>
            按 <code>course_id + condition_grade</code> 聚合，样本来自已完成的订单。
          </p>
          <BaseChart
            :option="courseChartOption"
            :loading="loading"
            :empty="!loading && !selectedCourseRows.length"
            height="320px"
          />
          <div v-if="selectedCourseRows.length" class="chart-caption">
            <span>当前课程：{{ selectedCourseName }}</span>
            <span>样本合计 {{ formatNumber(selectedCourseSampleTotal) }} 条</span>
          </div>
        </section>

        <section class="panel chart-panel">
          <div class="panel-heading">
            <div>
              <p class="eyebrow">SHELF DISTRIBUTION</p>
              <h2>分类书架，各自有多少本</h2>
            </div>
            <span class="source-pill">GROUP BY</span>
          </div>
          <p class="panel-desc">按分类统计挂牌总量与当前在售量，看看哪些书架最热闹。</p>
          <BaseChart
            :option="categoryChartOption"
            :loading="loading"
            :empty="!loading && !(overview.categories || []).length"
            height="360px"
          />
        </section>
      </div>

      <section class="panel chart-panel chart-panel--wide">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">MONTHLY RHYTHM</p>
            <h2>教材的流转节奏</h2>
          </div>
          <span class="source-pill"><el-icon><DataLine /></el-icon>近 24 个月有记录月份</span>
        </div>
        <p class="panel-desc">
          柱形表示每月订单总数与已完成订单数，折线表示已完成订单的成交额。数据按 <code>DATE_FORMAT(created_at, '%Y-%m')</code> 分组。
        </p>
        <BaseChart
          :option="monthChartOption"
          :loading="loading"
          :empty="!loading && !(overview.months || []).length"
          height="330px"
        />
      </section>

      <section class="panel table-panel">
        <div class="panel-heading table-heading">
          <div>
            <p class="eyebrow">v_course_price_stats</p>
            <h2>课程 × 成色成交价明细</h2>
          </div>
          <div class="panel-actions">
            <el-select v-model="tableCourseId" clearable placeholder="全部课程" class="table-select" aria-label="按课程筛选明细">
              <el-option
                v-for="course in priceCourseOptions"
                :key="course.course_id"
                :label="course.course_name"
                :value="course.course_id"
              />
            </el-select>
          </div>
        </div>
        <div v-if="courseTableError" class="inline-error">
          <span>课程成交价加载失败：{{ courseTableError }}</span>
          <el-button text type="primary" size="small" @click="loadAll">重试</el-button>
        </div>
        <div v-else-if="!loading && !courseTableTotal" class="table-empty">暂时没有成交样本</div>
        <div v-else class="table-scroll">
          <table class="stat-table">
            <thead>
              <tr>
                <th>课程</th>
                <th>成色</th>
                <th class="num">样本数</th>
                <th class="num">均价</th>
                <th class="num">最低</th>
                <th class="num">最高</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in courseTablePageRows" :key="`${row.course_id}-${row.condition_grade}`">
                <td>
                  <strong>{{ row.course_code }}</strong>
                  <span>{{ row.course_name }}</span>
                </td>
                <td><span class="condition-text" :class="`cond-${conditionTone(row.condition_grade)}`">{{ conditionLabel(row.condition_grade) }}</span></td>
                <td class="num">{{ formatNumber(row.sample_count) }}</td>
                <td class="num price">{{ formatMoney(row.avg_price) }}</td>
                <td class="num">{{ formatMoney(row.min_price) }}</td>
                <td class="num">{{ formatMoney(row.max_price) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="courseTableTotal > courseTablePageSize" class="pagination-wrap">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="courseTablePage"
            :page-size="courseTablePageSize"
            :total="courseTableTotal"
            @current-change="(page) => (courseTablePage = page)"
          />
        </div>
      </section>

      <section class="panel table-panel">
        <div class="panel-heading table-heading">
          <div>
            <p class="eyebrow">ROW_NUMBER() OVER (PARTITION BY course_code)</p>
            <h2>每门课程最低的三条在售教材</h2>
          </div>
          <span class="source-pill"><el-icon><Histogram /></el-icon>WINDOW</span>
        </div>
        <p class="panel-desc">先按课程分区、再按售价排序编号，最后只保留每门课的 1—3 名，分页在排名之后进行。</p>
        <div v-if="cheapestError" class="inline-error">
          <span>最低价榜单加载失败：{{ cheapestError }}</span>
          <el-button text type="primary" size="small" @click="loadCheapest">重试</el-button>
        </div>
        <div v-else-if="!cheapestLoading && !cheapestRows.length" class="table-empty">暂时没有在售挂牌</div>
        <div v-else class="table-scroll">
          <table class="stat-table cheapest-table">
            <thead>
              <tr>
                <th>排名</th>
                <th>课程</th>
                <th>教材</th>
                <th>成色</th>
                <th class="num">售价</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in cheapestRows" :key="row.listing_id">
                <td>
                  <span class="rank-badge" :class="{ 'rank-badge--first': row.price_rank === 1 }">
                    {{ row.price_rank }}
                  </span>
                </td>
                <td>
                  <strong>{{ row.course_code }}</strong>
                  <span>{{ row.course_name }}</span>
                </td>
                <td class="cheapest-title">
                  <router-link :to="{ name: 'listing-detail', params: { id: row.listing_id } }">{{ row.title }}</router-link>
                </td>
                <td><span class="condition-text" :class="`cond-${conditionTone(row.condition_grade)}`">{{ conditionLabel(row.condition_grade) }}</span></td>
                <td class="num price">{{ formatMoney(row.sale_price) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="cheapestTotal > cheapestPageSize" class="pagination-wrap">
          <el-pagination
            background
            layout="prev, pager, next"
            :current-page="cheapestPage"
            :page-size="cheapestPageSize"
            :total="cheapestTotal"
            @current-change="changeCheapestPage"
          />
        </div>
      </section>

      <section class="insight-footer">
        <div>
          <p class="eyebrow">FROM DATA TO DECISION</p>
          <h2>看完行情，再决定你的售价。</h2>
          <p>数据洞察提供的是成交基线；AI 估价会在同样的样本上给出更具体的建议区间和理由。</p>
        </div>
        <div class="insight-footer-actions">
          <router-link class="footer-button footer-button--primary" to="/ai">试试 AI 估价</router-link>
          <router-link class="footer-button" to="/">回到找教材</router-link>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import {
  Collection,
  DataAnalysis,
  DataLine,
  Histogram,
  Reading,
  User,
  View,
} from '@element-plus/icons-vue'
import BaseChart from '@/components/BaseChart.vue'
import PageHeader from '@/components/PageHeader.vue'
import { catalogApi, listingApi, statsApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import {
  CONDITION_OPTIONS,
  conditionLabel,
  conditionTone,
  formatMoney,
  formatNumber,
} from '@/utils/format'

const overview = ref({
  categories: [],
  months: [],
  repeat_buyers: 0,
  hot_keywords: [],
})
const courseRows = ref([])
const availableTotal = ref(0)
const availableCourseCount = ref(0)
const loading = ref(true)
const loadError = ref('')
const courseTableError = ref('')

const selectedCourseId = ref(null)
const tableCourseId = ref(null)
const courseTablePage = ref(1)
const courseTablePageSize = 8

const cheapestRows = ref([])
const cheapestTotal = ref(0)
const cheapestPage = ref(1)
const cheapestPageSize = 9
const cheapestLoading = ref(true)
const cheapestError = ref('')

const conditionOrder = ['NEW', 'LIKE_NEW', 'GOOD', 'FAIR', 'POOR']

const queryShowcase = [
  {
    tag: 'JOIN',
    title: '多表联接',
    description: '书目 × 课程 × 分类 × 卖家，组成 v_public_listing 的公开信息。',
  },
  {
    tag: 'GROUP BY',
    title: '分组聚合',
    description: '按课程与成色统计样本数、均价、最低价和最高价。',
  },
  {
    tag: 'SUBQUERY',
    title: '子查询',
    description: '统计完成订单超过一次的复购买家，衡量书循环的黏性。',
  },
  {
    tag: 'EXISTS',
    title: 'EXISTS',
    description: '筛选至少有一条在售挂牌的课程，供首页筛选器使用。',
  },
  {
    tag: 'WINDOW',
    title: '窗口函数',
    description: 'ROW_NUMBER() 按课程分区，找出每门课最低的三条在售教材。',
  },
  {
    tag: 'PAGE',
    title: '分页与排序',
    description: '首页按最新或价格排序，以 12 条一页真实查询公开数据。',
  },
]

const viewShowcase = [
  {
    name: 'v_public_listing',
    title: '公开挂牌视图',
    description: '首页搜索、教材详情与最低价榜单的公开数据来源，不暴露学号与手机号。',
  },
  {
    name: 'v_course_price_stats',
    title: '课程成交统计视图',
    description: '本页成交均价的来源，由已完成订单按课程和成色聚合。',
  },
  {
    name: 'v_available_listing',
    title: '可更新在售视图',
    description: '卖家在我的挂牌中改价时经过它更新，带 WITH CHECK OPTION（S7）。',
  },
  {
    name: 'v_ai_price_sample',
    title: 'AI 估价样本视图',
    description: '合并成交与挂牌样本，供 AI 估价读取脱敏价格区间。',
  },
]

const metrics = computed(() => [
  {
    label: '在售教材',
    value: formatNumber(availableTotal.value),
    icon: Reading,
    note: 'v_public_listing · status=AVAILABLE',
  },
  {
    label: '有书课程',
    value: formatNumber(availableCourseCount.value),
    icon: Collection,
    note: 'EXISTS · 至少一条在售挂牌',
  },
  {
    label: '成交样本',
    value: formatNumber(sampleTotal.value),
    icon: DataAnalysis,
    note: 'v_course_price_stats · 累计样本',
  },
  {
    label: '复购买家',
    value: formatNumber(overview.value.repeat_buyers || 0),
    icon: User,
    note: '已完成订单 > 1 次的买家',
  },
])

const priceCourseOptions = computed(() => {
  const map = new Map()
  for (const row of courseRows.value) {
    const item = map.get(row.course_id) || {
      course_id: row.course_id,
      course_name: row.course_name,
      total: 0,
    }
    item.total += Number(row.sample_count) || 0
    map.set(row.course_id, item)
  }
  return Array.from(map.values()).sort((a, b) => b.total - a.total)
})

const sampleTotal = computed(() => {
  const sum = courseRows.value.reduce((total, row) => total + (Number(row.sample_count) || 0), 0)
  return sum
})

const selectedCourseRows = computed(() =>
  courseRows.value
    .filter((row) => row.course_id === selectedCourseId.value)
    .sort((a, b) => conditionOrder.indexOf(a.condition_grade) - conditionOrder.indexOf(b.condition_grade)),
)

const selectedCourseName = computed(
  () => priceCourseOptions.value.find((course) => course.course_id === selectedCourseId.value)?.course_name || '—',
)

const selectedCourseSampleTotal = computed(() =>
  selectedCourseRows.value.reduce((total, row) => total + (Number(row.sample_count) || 0), 0),
)

const sortedCourseRows = computed(() =>
  [...courseRows.value].sort((a, b) => {
    if (a.course_id !== b.course_id) return a.course_id - b.course_id
    return conditionOrder.indexOf(a.condition_grade) - conditionOrder.indexOf(b.condition_grade)
  }),
)

const courseTableTotal = computed(() => {
  if (!tableCourseId.value) return sortedCourseRows.value.length
  return sortedCourseRows.value.filter((row) => row.course_id === tableCourseId.value).length
})

const courseTablePageRows = computed(() => {
  const rows = tableCourseId.value
    ? sortedCourseRows.value.filter((row) => row.course_id === tableCourseId.value)
    : sortedCourseRows.value
  const start = (courseTablePage.value - 1) * courseTablePageSize
  return rows.slice(start, start + courseTablePageSize)
})

const baseTextStyle = {
  color: '#7b857f',
  fontFamily: '"Microsoft YaHei UI", "Microsoft YaHei", sans-serif',
  fontSize: 11,
}

const courseChartOption = computed(() => ({
  color: ['#1f6f5c'],
  textStyle: baseTextStyle,
  tooltip: {
    trigger: 'axis',
    renderMode: 'richText',
    confine: true,
    axisPointer: { type: 'shadow' },
    formatter: (params) => {
      const point = params[0]
      const data = point?.data || {}
      return [
        selectedCourseName.value,
        `${point?.name || ''}：${formatMoney(point?.value)}`,
        `样本数：${formatNumber(data.sampleCount)} 条`,
        `区间：${formatMoney(data.minPrice)} — ${formatMoney(data.maxPrice)}`,
      ].join('\n')
    },
  },
  grid: { left: 10, right: 18, top: 20, bottom: 8, containLabel: true },
  xAxis: {
    type: 'category',
    data: selectedCourseRows.value.map((row) => conditionLabel(row.condition_grade)),
    axisLine: { lineStyle: { color: 'rgba(31, 42, 36, 0.13)' } },
    axisTick: { show: false },
    axisLabel: { color: '#6d7871', fontSize: 11 },
  },
  yAxis: {
    type: 'value',
    min: 0,
    axisLabel: { color: '#7b857f', formatter: (value) => `¥${value}` },
    splitLine: { lineStyle: { color: 'rgba(31, 42, 36, 0.07)', type: 'dashed' } },
  },
  series: [
    {
      type: 'bar',
      barWidth: '42%',
      data: selectedCourseRows.value.map((row) => ({
        value: Number(row.avg_price),
        sampleCount: row.sample_count,
        minPrice: row.min_price,
        maxPrice: row.max_price,
        itemStyle: { borderRadius: [7, 7, 0, 0] },
      })),
      label: { show: true, position: 'top', color: '#43514a', fontFamily: baseTextStyle.fontFamily, fontSize: 11, formatter: (params) => formatMoney(params.value) },
    },
  ],
}))

const categoryChartOption = computed(() => {
  const categories = overview.value.categories || []
  return {
    color: ['#1f6f5c', '#d69a4e'],
    textStyle: baseTextStyle,
    tooltip: { trigger: 'axis', renderMode: 'richText', axisPointer: { type: 'shadow' }, valueFormatter: (value) => `${formatNumber(value)} 条` },
    legend: { top: 0, right: 8, textStyle: { color: '#6d7871', fontSize: 11 }, itemWidth: 12, itemHeight: 8 },
    grid: { left: 6, right: 20, top: 36, bottom: 4, containLabel: true },
    xAxis: {
      type: 'value',
      axisLabel: { color: '#7b857f', fontSize: 11 },
      splitLine: { lineStyle: { color: 'rgba(31, 42, 36, 0.07)', type: 'dashed' } },
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: categories.map((item) => item.category_name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#56625c', fontSize: 11, width: 100, overflow: 'truncate' },
    },
    series: [
      {
        name: '挂牌总量',
        type: 'bar',
        barWidth: 9,
        data: categories.map((item) => ({ value: Number(item.total), itemStyle: { borderRadius: [0, 5, 5, 0] } })),
      },
      {
        name: '在售',
        type: 'bar',
        barWidth: 9,
        data: categories.map((item) => ({ value: Number(item.available), itemStyle: { borderRadius: [0, 5, 5, 0] } })),
      },
    ],
  }
})

const monthChartOption = computed(() => {
  const months = [...(overview.value.months || [])].reverse()
  const labels = months.map((item) => `${String(item.month).slice(2, 4)}/${String(item.month).slice(5, 7)}`)
  return {
    color: ['#a9cfc3', '#1f6f5c', '#d69a4e'],
    textStyle: baseTextStyle,
    tooltip: { trigger: 'axis', renderMode: 'richText', confine: true },
    legend: { top: 0, right: 8, textStyle: { color: '#6d7871', fontSize: 11 }, itemWidth: 12, itemHeight: 8 },
    grid: { left: 12, right: 20, top: 42, bottom: 4, containLabel: true },
    xAxis: {
      type: 'category',
      data: labels,
      axisLine: { lineStyle: { color: 'rgba(31, 42, 36, 0.13)' } },
      axisTick: { show: false },
      axisLabel: { color: '#7b857f', fontSize: 10, interval: 'auto' },
    },
    yAxis: [
      {
        type: 'value',
        name: '订单数',
        nameTextStyle: { color: '#7b857f', fontSize: 10, padding: [0, 0, 4, 0] },
        axisLabel: { color: '#7b857f', fontSize: 10 },
        splitLine: { lineStyle: { color: 'rgba(31, 42, 36, 0.07)', type: 'dashed' } },
      },
      {
        type: 'value',
        name: '成交额',
        nameTextStyle: { color: '#7b857f', fontSize: 10, padding: [0, 0, 4, 0] },
        axisLabel: { color: '#7b857f', fontSize: 10, formatter: (value) => `¥${value}` },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: '订单数',
        type: 'bar',
        stack: 'orders',
        barWidth: '38%',
        data: months.map((item) => Number(item.total)),
        tooltip: { valueFormatter: (value) => `${formatNumber(value)} 单` },
        itemStyle: { borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '已完成',
        type: 'bar',
        stack: 'orders',
        barWidth: '38%',
        data: months.map((item) => Number(item.completed)),
        tooltip: { valueFormatter: (value) => `${formatNumber(value)} 单` },
        itemStyle: { borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '成交额',
        type: 'line',
        yAxisIndex: 1,
        smooth: 0.3,
        symbolSize: 5,
        data: months.map((item) => Number(item.turnover)),
        tooltip: { valueFormatter: (value) => formatMoney(value) },
        lineStyle: { width: 2 },
      },
    ],
  }
})

async function fetchAllPages(fetcher) {
  const items = []
  let page = 1
  let total = 0
  do {
    const data = await fetcher({ page, page_size: 100 })
    const batch = data.items || []
    total = data.total || 0
    items.push(...batch)
    if (!batch.length) break
    page += 1
  } while (items.length < total && page <= 20)
  return items
}

async function loadAnalytics() {
  loading.value = true
  loadError.value = ''
  courseTableError.value = ''
  const tasks = [
    {
      label: '分类与月度概览',
      run: async () => {
        overview.value = await statsApi.overview()
      },
    },
    {
      label: '课程成交价视图',
      run: async () => {
        courseRows.value = await fetchAllPages((params) => statsApi.coursePrices(params))
      },
    },
    {
      label: '有书课程（EXISTS）',
      run: async () => {
        const courses = await catalogApi.courses({ available_only: true })
        availableCourseCount.value = courses.length
      },
    },
    {
      label: '在售教材总数',
      run: async () => {
        const listings = await listingApi.list({ page: 1, page_size: 1 })
        availableTotal.value = listings.total || 0
      },
    },
  ]
  const results = await Promise.allSettled(tasks.map((task) => task.run()))
  const errors = []
  results.forEach((result, index) => {
    if (result.status === 'rejected') errors.push(`${tasks[index].label}：${getErrorMessage(result.reason, '加载失败')}`)
  })
  if (errors.length) {
    loadError.value = `部分数据未能加载：${errors.join('；')}`
    if (results[1]?.status === 'rejected') courseTableError.value = getErrorMessage(results[1].reason, '加载失败')
  }
  if (!priceCourseOptions.value.some((course) => course.course_id === selectedCourseId.value)) {
    selectedCourseId.value = priceCourseOptions.value[0]?.course_id ?? null
  }
  loading.value = false
}

async function loadCheapest() {
  cheapestLoading.value = true
  cheapestError.value = ''
  try {
    const data = await statsApi.cheapest({ page: cheapestPage.value, page_size: cheapestPageSize })
    cheapestRows.value = data.items || []
    cheapestTotal.value = data.total || 0
    if (!cheapestRows.value.length && cheapestTotal.value > 0 && cheapestPage.value > 1) {
      cheapestPage.value -= 1
      await loadCheapest()
    }
  } catch (error) {
    cheapestRows.value = []
    cheapestTotal.value = 0
    cheapestError.value = getErrorMessage(error, '加载失败')
  } finally {
    cheapestLoading.value = false
  }
}

async function changeCheapestPage(page) {
  cheapestPage.value = page
  await loadCheapest()
}

async function loadAll() {
  await Promise.all([loadAnalytics(), loadCheapest()])
}

watch(tableCourseId, () => {
  courseTablePage.value = 1
})

watch(courseTableTotal, (total) => {
  if (courseTablePage.value > 1 && (courseTablePage.value - 1) * courseTablePageSize >= total) {
    courseTablePage.value = 1
  }
})

onMounted(loadAll)
</script>

<style scoped>
.insights-page {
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
.header-link--primary {
  color: #fff8ec;
  background: var(--bc-primary);
  border-color: transparent;
}
.load-alert {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}
.load-alert .el-alert {
  flex: 1;
}
.insight-metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 26px;
}
.metric-card {
  position: relative;
  display: flex;
  align-items: flex-start;
  gap: 13px;
  min-height: 132px;
  padding: 20px;
  overflow: hidden;
  background: rgba(255, 253, 248, 0.82);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: 0 8px 22px rgba(31, 42, 36, 0.035);
}
.metric-card::after {
  content: '';
  position: absolute;
  right: -35px;
  bottom: -45px;
  width: 110px;
  height: 110px;
  border: 1px solid rgba(31, 111, 92, 0.11);
  border-radius: 50%;
}
.metric-icon {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 38px;
  height: 38px;
  color: var(--bc-primary);
  font-size: 18px;
  background: var(--bc-primary-soft);
  border-radius: 12px;
}
.metric-card div {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.metric-card strong {
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 31px;
  line-height: 1.1;
}
.metric-card span {
  color: var(--bc-ink-soft);
  font-size: 12px;
  font-weight: 600;
}
.metric-card small {
  position: absolute;
  left: 20px;
  bottom: 15px;
  max-width: calc(100% - 40px);
  overflow: hidden;
  color: var(--bc-muted-light);
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.method-grid {
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  gap: 20px;
  margin-bottom: 20px;
}
.method-card {
  padding: 23px 25px;
}
.method-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 19px;
}
.method-heading h2,
.panel-heading h2 {
  margin: 0;
  font-size: 21px;
  line-height: 1.35;
}
.method-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px 22px;
}
.method-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 12px;
  border-top: 1px solid var(--bc-border);
}
.method-tag {
  color: var(--bc-accent-strong);
  font-family: 'Segoe UI', sans-serif;
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.13em;
}
.method-item strong {
  font-size: 13px;
}
.method-item p {
  margin: 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.view-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.view-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--bc-border);
}
.view-item:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}
.view-item code {
  flex: 0 0 143px;
  padding: 3px 6px;
  color: var(--bc-primary-deep);
  font-size: 10px;
  font-family: Consolas, 'Courier New', monospace;
  background: var(--bc-primary-soft);
  border-radius: 5px;
  overflow-wrap: anywhere;
}
.view-item strong {
  display: block;
  font-size: 12px;
}
.view-item p {
  margin: 3px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.65;
}
.chart-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 12px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-actions {
  flex: none;
}
.panel-desc {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin: -3px 0 14px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.7;
}
.panel-desc code {
  color: var(--bc-primary-deep);
  font-size: 10px;
  background: rgba(31, 111, 92, 0.08);
  border-radius: 4px;
  padding: 2px 5px;
}
.chart-panel {
  min-width: 0;
  padding: 23px 25px 17px;
}
.chart-panel--wide {
  margin-bottom: 20px;
}
.course-select {
  width: 165px;
}
.chart-caption {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 2px 2px 0;
  color: var(--bc-muted-light);
  font-size: 11px;
}
.table-panel {
  margin-bottom: 20px;
  padding: 23px 25px 16px;
}
.table-heading {
  margin-bottom: 8px;
}
.table-select {
  width: 170px;
}
.table-scroll {
  overflow-x: auto;
  margin: 0 -9px;
}
.stat-table {
  width: 100%;
  min-width: 620px;
  border-collapse: collapse;
  text-align: left;
}
.stat-table th {
  padding: 11px 9px;
  color: var(--bc-muted);
  font-size: 11px;
  font-weight: 700;
  border-bottom: 1px solid var(--bc-border);
  white-space: nowrap;
}
.stat-table td {
  padding: 13px 9px;
  color: var(--bc-ink-soft);
  font-size: 12px;
  border-bottom: 1px solid rgba(31, 42, 36, 0.065);
  vertical-align: middle;
}
.stat-table tbody tr:last-child td {
  border-bottom: 0;
}
.stat-table tbody tr:hover {
  background: rgba(31, 111, 92, 0.025);
}
.stat-table td strong {
  display: block;
  color: var(--bc-primary-deep);
  font-size: 11px;
  letter-spacing: 0.04em;
}
.stat-table td span:not(.condition-text):not(.rank-badge) {
  display: block;
  margin-top: 2px;
  color: var(--bc-muted-light);
  font-size: 11px;
}
.stat-table .num {
  text-align: right;
  white-space: nowrap;
}
.stat-table .price {
  color: var(--bc-accent-strong);
  font-weight: 700;
}
.condition-text {
  display: inline-block;
  padding: 4px 7px;
  font-size: 10px;
  font-weight: 700;
  border-radius: 999px;
  white-space: nowrap;
}
.cond-new {
  color: #1e6b4c;
  background: #e6f3ea;
}
.cond-like-new {
  color: #2d657d;
  background: #e8f2f6;
}
.cond-good {
  color: #83600f;
  background: #f8f0dc;
}
.cond-fair {
  color: #8b5a37;
  background: #f7eee5;
}
.cond-poor {
  color: #86504e;
  background: #f7e9e8;
}
.cheapest-table {
  min-width: 680px;
}
.rank-badge {
  display: inline-grid;
  place-items: center;
  width: 25px;
  height: 25px;
  color: var(--bc-muted);
  font-family: Georgia, serif;
  font-size: 13px;
  border: 1px solid rgba(31, 42, 36, 0.14);
  border-radius: 50%;
}
.rank-badge--first {
  color: #8a5b15;
  background: var(--bc-accent-soft);
  border-color: rgba(170, 101, 31, 0.21);
}
.cheapest-title {
  max-width: 300px;
}
.cheapest-title a {
  color: var(--bc-ink);
  font-weight: 600;
}
.cheapest-title a:hover {
  color: var(--bc-primary);
}
.inline-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 12px 14px;
  color: var(--bc-danger);
  font-size: 12px;
  background: #faecea;
  border-radius: 10px;
}
.table-empty {
  padding: 32px 0;
  color: var(--bc-muted);
  font-size: 13px;
  text-align: center;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 17px;
}
.insight-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  margin-top: 10px;
  padding: 29px 30px;
  color: #fff8ec;
  background:
    radial-gradient(500px 280px at 90% 0%, rgba(214, 154, 78, 0.2), transparent 70%),
    #19483d;
  border-radius: var(--bc-radius-md);
}
.insight-footer h2 {
  margin: 4px 0 0;
  font-size: 26px;
  color: #fff8ec;
}
.insight-footer p:not(.eyebrow) {
  max-width: 520px;
  margin: 9px 0 0;
  color: rgba(255, 248, 236, 0.67);
  font-size: 12px;
  line-height: 1.8;
}
.insight-footer .eyebrow {
  margin-bottom: 0;
  color: #dcb174;
}
.insight-footer-actions {
  display: flex;
  flex: none;
  gap: 9px;
}
.footer-button {
  padding: 11px 16px;
  color: #fff8ec;
  font-size: 12px;
  font-weight: 700;
  border: 1px solid rgba(255, 248, 236, 0.25);
  border-radius: 999px;
}
.footer-button--primary {
  color: var(--bc-primary-deep);
  background: #f0d09b;
  border-color: transparent;
}
@media (max-width: 1100px) {
  .insight-metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .method-grid,
  .chart-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 720px) {
  .insights-page {
    padding-top: 30px;
  }
  .insight-metrics {
    gap: 12px;
  }
  .metric-card {
    padding: 16px;
    min-height: 125px;
  }
  .metric-card strong {
    font-size: 25px;
  }
  .metric-card small {
    left: 16px;
  }
  .method-card,
  .chart-panel,
  .table-panel {
    padding: 19px;
  }
  .method-list {
    grid-template-columns: 1fr;
  }
  .method-heading,
  .panel-heading {
    flex-direction: column;
    gap: 12px;
  }
  .panel-actions {
    width: 100%;
  }
  .course-select,
  .table-select {
    width: 100%;
  }
  .view-item {
    flex-direction: column;
    gap: 6px;
  }
  .view-item code {
    flex: none;
  }
  .chart-caption {
    flex-direction: column;
    gap: 3px;
  }
  .insight-footer {
    align-items: flex-start;
    flex-direction: column;
    padding: 24px;
  }
  .insight-footer-actions {
    flex-wrap: wrap;
  }
}
@media (max-width: 480px) {
  .insight-metrics {
    grid-template-columns: 1fr;
  }
  .load-alert {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
