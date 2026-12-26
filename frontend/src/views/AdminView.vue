<template>
  <div class="admin-page">
    <div class="container">
      <PageHeader
        eyebrow="ACCEPTANCE CENTER"
        title="验收中心"
        description="把数据库实验的 21 个验收点变成可操作的入口：对象、索引、事件、审计、CSV 导入、并发实验和备份状态都在这里。"
      >
        <template #actions>
          <span class="role-state" :class="{ 'is-write': canWrite }">
            <el-icon><component :is="canWrite ? Setting : Lock" /></el-icon>
            {{ canWrite ? '管理员 · 可写' : '审计员 · 只读' }}
          </span>
          <el-button :loading="loading" plain native-type="button" @click="loadAcceptance">
            <el-icon><Refresh /></el-icon>
            刷新验收数据
          </el-button>
        </template>
      </PageHeader>

      <el-alert
        v-if="errorMessage"
        class="admin-error"
        type="error"
        :closable="false"
        show-icon
        :title="errorMessage"
      >
        <template #default>
          <el-button plain size="small" @click="loadAcceptance">重新加载</el-button>
        </template>
      </el-alert>

      <div ref="tabsRef" class="admin-tabs" role="tablist" aria-label="验收中心页面">
        <button
          v-for="tab in tabs"
          :key="tab.value"
          type="button"
          role="tab"
          class="admin-tab"
          :class="{ 'is-active': activeTab === tab.value }"
          :aria-selected="activeTab === tab.value"
          @click="selectTab(tab.value)"
        >
          {{ tab.label }}
        </button>
      </div>

      <div class="admin-content" role="tabpanel">
        <AdminOverviewTab
          v-if="activeTab === 'overview'"
          :acceptance="acceptance"
          :loading="loading"
          :can-write="canWrite"
          @navigate="handleNavigate"
          @refresh="loadAcceptance"
        />
        <AdminObjectsTab v-else-if="activeTab === 'objects'" :acceptance="acceptance" :loading="loading" />
        <AdminIndexesTab v-else-if="activeTab === 'indexes'" :acceptance="acceptance" :loading="loading" />
        <AdminEventsTab v-else-if="activeTab === 'events'" />
        <AdminImportTab v-else-if="activeTab === 'import'" :can-write="canWrite" @refresh="loadAcceptance" />
        <AdminConcurrencyTab v-else-if="activeTab === 'concurrency'" :can-write="canWrite" />
        <AdminBackupTab v-else-if="activeTab === 'backup'" :acceptance="acceptance" :loading="loading" :can-write="canWrite" @changed="loadAcceptance" />
      </div>

      <div class="admin-footnote">
        <el-icon><InfoFilled /></el-icon>
        <p>
          页面所有数字来自当前 FastAPI 与 MySQL 会话；验收中心不提供任意 SQL 输入，也不把失败结果包装成成功。
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  InfoFilled,
  Lock,
  Refresh,
  Setting,
} from '@element-plus/icons-vue'
import AdminBackupTab from '@/components/AdminBackupTab.vue'
import AdminConcurrencyTab from '@/components/AdminConcurrencyTab.vue'
import AdminEventsTab from '@/components/AdminEventsTab.vue'
import AdminImportTab from '@/components/AdminImportTab.vue'
import AdminIndexesTab from '@/components/AdminIndexesTab.vue'
import AdminObjectsTab from '@/components/AdminObjectsTab.vue'
import AdminOverviewTab from '@/components/AdminOverviewTab.vue'
import PageHeader from '@/components/PageHeader.vue'
import { adminApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuth } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const tabs = [
  { value: 'overview', label: '验收总览' },
  { value: 'objects', label: '数据库对象' },
  { value: 'indexes', label: '索引' },
  { value: 'events', label: '事件与审计' },
  { value: 'import', label: 'CSV 导入' },
  { value: 'concurrency', label: '并发实验' },
  { value: 'backup', label: '备份与恢复' },
]
const tabValues = tabs.map((tab) => tab.value)

const activeTab = ref('overview')
const acceptance = ref(null)
const loading = ref(true)
const errorMessage = ref('')
const tabsRef = ref(null)

const canWrite = computed(() => auth.isAdmin.value && !auth.isAuditor.value)

function readTabFromQuery() {
  const raw = route.query.tab
  const value = Array.isArray(raw) ? raw[0] : raw
  activeTab.value = tabValues.includes(value) ? value : 'overview'
}

// Keep the tab in sync when the header link or browser navigation changes ?tab=.
// Internal tab clicks already set activeTab, so this only acts on external changes.
watch(
  () => route.query.tab,
  (raw) => {
    const value = Array.isArray(raw) ? raw[0] : raw
    const next = tabValues.includes(value) ? value : 'overview'
    if (next === activeTab.value) return
    activeTab.value = next
    nextTick(() => {
      tabsRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  },
)

async function loadAcceptance() {
  loading.value = true
  errorMessage.value = ''
  try {
    acceptance.value = await adminApi.acceptance()
  } catch (error) {
    errorMessage.value = getErrorMessage(error, '验收数据加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function selectTab(value, { scroll = true } = {}) {
  if (!tabValues.includes(value)) return
  activeTab.value = value
  router.replace({ name: 'admin', query: { tab: value } }).catch(() => {})
  if (scroll) {
    await nextTick()
    tabsRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

function handleNavigate(target) {
  if (!target) return
  if (target.type === 'tab') {
    selectTab(target.value)
  } else if (target.type === 'route') {
    router.push(target.route).catch(() => {})
  }
}

onMounted(async () => {
  readTabFromQuery()
  await loadAcceptance()
})
</script>

<style scoped>
.admin-page {
  padding: 44px 0 78px;
}
.role-state {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 8px 12px;
  color: var(--bc-muted);
  font-size: 11px;
  font-weight: 700;
  background: rgba(255, 253, 248, 0.68);
  border: 1px solid var(--bc-border);
  border-radius: 999px;
}
.role-state.is-write {
  color: var(--bc-primary-deep);
  background: var(--bc-primary-soft);
  border-color: rgba(31, 111, 92, 0.13);
}
.admin-error {
  margin-bottom: 18px;
}
.admin-tabs {
  display: flex;
  gap: 4px;
  padding: 5px;
  margin-bottom: 22px;
  overflow-x: auto;
  background: rgba(255, 253, 248, 0.65);
  border: 1px solid var(--bc-border);
  border-radius: 14px;
  scroll-margin-top: 90px;
  scrollbar-width: none;
}
.admin-tabs::-webkit-scrollbar {
  display: none;
}
.admin-tab {
  flex: 1;
  min-width: 86px;
  padding: 11px 12px;
  color: var(--bc-muted);
  font: inherit;
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
  background: transparent;
  border: 0;
  border-radius: 10px;
  cursor: pointer;
  transition: color 0.2s ease, background 0.2s ease, box-shadow 0.2s ease;
}
.admin-tab:hover {
  color: var(--bc-primary);
}
.admin-tab.is-active {
  color: var(--bc-primary-deep);
  background: #fffdf8;
  box-shadow: 0 4px 12px rgba(31, 42, 36, 0.08);
}
.admin-content {
  min-height: 380px;
}
.admin-footnote {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding-top: 22px;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.admin-footnote .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.admin-footnote p {
  margin: 0;
}
@media (max-width: 760px) {
  .admin-page {
    padding-top: 30px;
  }
  .admin-tab {
    flex: 0 0 auto;
    min-width: 90px;
  }
  .admin-tabs {
    justify-content: flex-start;
  }
}
</style>
