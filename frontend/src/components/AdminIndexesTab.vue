<template>
  <div class="indexes-tab">
    <div class="index-stats">
      <div class="index-stat">
        <span class="stat-icon"><el-icon><Connection /></el-icon></span>
        <div><strong>{{ indexes.length }}</strong><span>索引总数</span></div>
      </div>
      <div class="index-stat">
        <span class="stat-icon"><el-icon><Lock /></el-icon></span>
        <div><strong>{{ uniqueCount }}</strong><span>唯一索引（含主键）</span></div>
      </div>
      <div class="index-stat">
        <span class="stat-icon"><el-icon><Collection /></el-icon></span>
        <div><strong>{{ compositeCount }}</strong><span>复合索引</span></div>
      </div>
      <div class="index-stat">
        <span class="stat-icon"><el-icon><DataBoard /></el-icon></span>
        <div><strong>{{ hashCount }}</strong><span>HASH 索引</span></div>
      </div>
    </div>

    <section class="panel index-panel" v-loading="loading">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">S8 — S12 · INDEXES</p>
          <h2>索引清单与快速筛选</h2>
        </div>
        <span class="source-pill"><el-icon><Connection /></el-icon>information_schema.statistics</span>
      </div>
      <p class="panel-desc">
        索引由 A 的 <code>db/02_indexes.sql</code> 创建；InnoDB 表的主索引显示为 BTREE，<code>hot_keyword_cache</code> 为 MEMORY 表，使用 HASH 索引。下面的筛选只作用于本页已加载的真实清单。
      </p>

      <div class="index-toolbar">
        <el-input
          v-model="keyword"
          class="index-search"
          clearable
          :prefix-icon="Search"
          placeholder="搜索表名、索引名或字段"
          aria-label="搜索索引"
        />
        <div class="filter-pills" role="group" aria-label="索引类型筛选">
          <button
            v-for="filter in filters"
            :key="filter.value"
            type="button"
            class="filter-pill"
            :class="{ 'is-active': activeFilter === filter.value }"
            :aria-pressed="activeFilter === filter.value"
            @click="activeFilter = filter.value"
          >
            {{ filter.label }}
          </button>
        </div>
      </div>

      <div class="table-scroll">
        <table class="index-table">
          <thead>
            <tr>
              <th>表</th>
              <th>索引名</th>
              <th>类型</th>
              <th>字段（按序）</th>
              <th>约束</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="index in filteredIndexes" :key="`${index.table_name}-${index.name}`">
              <td><code>{{ index.table_name }}</code></td>
              <td><span class="index-name">{{ index.name }}</span></td>
              <td><span class="type-tag" :class="typeClass(index.type)">{{ index.type }}</span></td>
              <td><span class="fields">{{ index.fields || '—' }}</span></td>
              <td>
                <span v-if="isUnique(index)" class="unique-tag">UNIQUE</span>
                <span v-else class="normal-tag">普通</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!filteredIndexes.length" class="index-empty">
        {{ indexes.length ? '没有匹配这个关键词/类型的索引。' : '当前账号看不到索引元数据，请确认 information_schema 权限。' }}
      </p>
      <div class="index-count">
        当前显示 <strong>{{ filteredIndexes.length }}</strong> / {{ indexes.length }} 条索引
      </div>
    </section>

    <div class="index-note">
      <el-icon><InfoFilled /></el-icon>
      <p>
        S9 的唯一索引会在重复学号、手机号指纹、订单号和幂等键时直接报错；S10 的复合索引服务于首页的 <code>status + campus + created_at</code> 组合条件；S12 的 HASH 索引只在 MEMORY 引擎上生效。
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import {
  Collection,
  Connection,
  DataBoard,
  InfoFilled,
  Lock,
  Search,
} from '@element-plus/icons-vue'

const props = defineProps({
  acceptance: { type: Object, default: null },
  loading: { type: Boolean, default: false },
})

const keyword = ref('')
const activeFilter = ref('all')

const filters = [
  { value: 'all', label: '全部' },
  { value: 'unique', label: '唯一' },
  { value: 'hash', label: 'HASH' },
  { value: 'composite', label: '复合' },
  { value: 'book', label: 'book 表' },
]

const indexes = computed(() => props.acceptance?.indexes || [])

function isUnique(row) {
  return Number(row.non_unique) === 0
}

function isComposite(row) {
  return String(row.fields || '').includes(',')
}

function typeClass(type) {
  const value = String(type || '').toUpperCase()
  if (value === 'HASH') return 'type-hash'
  if (value === 'FULLTEXT') return 'type-fulltext'
  return 'type-btree'
}

const uniqueCount = computed(() => indexes.value.filter(isUnique).length)
const compositeCount = computed(() => indexes.value.filter(isComposite).length)
const hashCount = computed(
  () => indexes.value.filter((row) => String(row.type || '').toUpperCase() === 'HASH').length,
)

const filteredIndexes = computed(() => {
  const term = keyword.value.trim().toLowerCase()
  return indexes.value.filter((row) => {
    if (activeFilter.value === 'unique' && !isUnique(row)) return false
    if (activeFilter.value === 'hash' && String(row.type || '').toUpperCase() !== 'HASH') return false
    if (activeFilter.value === 'composite' && !isComposite(row)) return false
    if (activeFilter.value === 'book' && row.table_name !== 'book') return false
    if (!term && activeFilter.value === 'all') return true
    if (!term) return true
    return [row.table_name, row.name, row.type, row.fields]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(term))
  })
})
</script>

<style scoped>
.index-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 13px;
  margin-bottom: 20px;
}
.index-stat {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 15px 17px;
  background: rgba(255, 253, 248, 0.8);
  border: 1px solid var(--bc-border);
  border-radius: 13px;
}
.stat-icon {
  display: inline-grid;
  place-items: center;
  width: 34px;
  height: 34px;
  color: var(--bc-primary);
  font-size: 16px;
  background: var(--bc-primary-soft);
  border-radius: 10px;
}
.index-stat div {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.index-stat strong {
  font-family: var(--bc-font-heading);
  font-size: 25px;
  line-height: 1.1;
}
.index-stat span:not(.stat-icon) {
  color: var(--bc-muted);
  font-size: 10px;
}
.index-panel {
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
  margin: 0 0 17px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.panel-desc code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10px;
}
.index-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 15px;
}
.index-search {
  width: 260px;
}
.filter-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.filter-pill {
  padding: 6px 11px;
  color: var(--bc-muted);
  font: inherit;
  font-size: 11px;
  font-weight: 600;
  background: rgba(31, 42, 36, 0.035);
  border: 1px solid transparent;
  border-radius: 999px;
  cursor: pointer;
  transition: color 0.2s ease, background 0.2s ease;
}
.filter-pill:hover {
  color: var(--bc-primary);
}
.filter-pill.is-active {
  color: #fff8ec;
  background: var(--bc-primary);
}
.table-scroll {
  overflow-x: auto;
  margin: 0 -8px;
}
.index-table {
  width: 100%;
  min-width: 700px;
  border-collapse: collapse;
  text-align: left;
}
.index-table th {
  padding: 10px 8px;
  color: var(--bc-muted);
  font-size: 10.5px;
  font-weight: 700;
  border-bottom: 1px solid var(--bc-border);
  white-space: nowrap;
}
.index-table td {
  padding: 11px 8px;
  color: var(--bc-ink-soft);
  font-size: 11.5px;
  border-bottom: 1px solid rgba(31, 42, 36, 0.065);
}
.index-table tbody tr:last-child td {
  border-bottom: 0;
}
.index-table tbody tr:hover {
  background: rgba(31, 111, 92, 0.025);
}
.index-table code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 11px;
}
.index-name {
  color: var(--bc-ink-soft);
  font-family: Consolas, 'Courier New', monospace;
  font-size: 10.5px;
  overflow-wrap: anywhere;
}
.type-tag,
.unique-tag,
.normal-tag {
  display: inline-block;
  padding: 3px 6px;
  font-size: 9px;
  font-weight: 700;
  border-radius: 5px;
  white-space: nowrap;
}
.type-btree {
  color: var(--bc-primary-deep);
  background: var(--bc-primary-soft);
}
.type-hash {
  color: #8a5b15;
  background: var(--bc-accent-soft);
}
.type-fulltext {
  color: #4b5d8a;
  background: #e9edf7;
}
.unique-tag {
  color: var(--bc-primary);
  background: rgba(31, 111, 92, 0.075);
}
.normal-tag {
  color: var(--bc-muted);
  background: rgba(31, 42, 36, 0.045);
}
.fields {
  color: var(--bc-ink-soft);
  font-family: Consolas, 'Courier New', monospace;
  font-size: 10.5px;
  white-space: nowrap;
}
.index-empty {
  padding: 22px 0 8px;
  margin: 0;
  color: var(--bc-muted);
  font-size: 12px;
  text-align: center;
}
.index-count {
  padding-top: 13px;
  margin-top: 4px;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  border-top: 1px solid var(--bc-border);
  text-align: right;
}
.index-count strong {
  color: var(--bc-primary);
}
.index-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 16px 2px 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.index-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.index-note p {
  margin: 0;
}
.index-note code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
@media (max-width: 900px) {
  .index-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .index-panel {
    padding: 19px;
  }
  .panel-heading {
    flex-direction: column;
  }
}
@media (max-width: 520px) {
  .index-search {
    width: 100%;
  }
}
</style>
