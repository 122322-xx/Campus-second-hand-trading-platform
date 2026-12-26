<template>
  <div class="my-listings-page">
    <div class="container">
      <PageHeader
        eyebrow="MY SHELF"
        title="我的挂牌"
        description="管理你发布的每一本教材。改价会经过版本号乐观锁；如遇到状态变化，刷新后重新确认即可。"
      >
        <template #actions>
          <router-link class="publish-link" to="/publish">
            <el-icon><Plus /></el-icon>
            发布新教材
          </router-link>
        </template>
      </PageHeader>

      <div v-if="loading" class="my-list-stack" aria-label="正在加载我的挂牌">
        <div v-for="index in 3" :key="index" class="my-listing-skeleton">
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

      <template v-else-if="listings.length">
        <div class="my-list-stack">
          <article v-for="item in listings" :key="item.listing_id" class="my-listing">
            <router-link class="my-cover" :to="{ name: 'listing-detail', params: { id: item.listing_id } }">
              <BookCover :title="item.title" :author="item.author" :cover-url="item.cover_url" size="sm" />
            </router-link>
            <div class="my-copy">
              <div class="my-topline">
                <router-link class="my-course" :to="{ name: 'listing-detail', params: { id: item.listing_id } }">
                  {{ item.course_code }} · {{ item.course_name }}
                </router-link>
                <StatusPill :label="listingStatusLabel(item.status)" :tone="LISTING_STATUS_META[item.status]?.tone" />
              </div>
              <router-link class="my-title" :to="{ name: 'listing-detail', params: { id: item.listing_id } }">
                {{ item.title }}
              </router-link>
              <div class="my-meta">
                <span>{{ item.author }}</span>
                <span>{{ item.campus }}</span>
                <span>版本 #{{ item.version }}</span>
                <span>{{ formatDateTime(item.created_at) }} 发布</span>
              </div>
              <p class="my-description">{{ item.description || '暂未填写成色与交易说明。' }}</p>
            </div>
            <div class="my-side">
              <div class="my-price">
                <strong>{{ formatMoney(item.sale_price) }}</strong>
                <s v-if="hasDiscount(item)">{{ formatMoney(item.original_price) }}</s>
              </div>
              <div v-if="['AVAILABLE', 'OFFLINE'].includes(item.status)" class="my-actions">
                <el-button v-if="item.status === 'AVAILABLE'" text type="primary" @click="openEdit(item)">改价</el-button>
                <el-button
                  v-if="item.status === 'AVAILABLE'"
                  text
                  type="warning"
                  :loading="statusLoadingId === item.listing_id"
                  @click="toggleStatus(item)"
                >
                  下架
                </el-button>
                <el-button
                  v-else-if="item.status === 'OFFLINE'"
                  text
                  type="primary"
                  :loading="statusLoadingId === item.listing_id"
                  @click="toggleStatus(item)"
                >
                  上架
                </el-button>
              </div>
            </div>
          </article>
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
        title="书架还是空的"
        description="把读过、暂时用不到的教材发布出来，让它在这个学期遇到新的读者。"
      >
        <router-link class="empty-publish" to="/publish">发布第一本教材</router-link>
      </EmptyState>
    </div>

    <el-dialog v-model="editVisible" title="修改售价与说明" width="500px" destroy-on-close>
      <div v-if="editing" class="edit-form">
        <div class="edit-book">
          <span class="edit-book-title">{{ editing.title }}</span>
          <span>原价 {{ formatMoney(editing.original_price) }} · 版本 #{{ editing.version }}</span>
        </div>
        <el-form ref="editFormRef" :model="editForm" :rules="editRules" label-position="top" @submit.prevent="saveEdit">
          <el-form-item label="新售价" prop="sale_price">
            <el-input-number
              v-model="editForm.sale_price"
              :controls="false"
              :min="0.01"
              :max="99999.99"
              :precision="2"
              :step="0.01"
              placeholder="0.00"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="成色与交易说明" prop="description">
            <el-input
              v-model="editForm.description"
              type="textarea"
              :rows="4"
              maxlength="2000"
              show-word-limit
              placeholder="补充成色或见面说明"
            />
          </el-form-item>
        </el-form>
        <div v-if="editError" class="edit-error" role="alert">{{ editError }}</div>
        <div class="edit-note">
          <el-icon><InfoFilled /></el-icon>
          <span>保存会递增版本号；如其他页面已修改这本挂牌，系统会要求你刷新后重试。</span>
        </div>
      </div>
      <template #footer>
        <el-button native-type="button" @click="editVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="editSubmitting"
          :disabled="!editHasChanges"
          native-type="button"
          @click="saveEdit"
        >
          保存修改
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { InfoFilled, Plus } from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import EmptyState from '@/components/EmptyState.vue'
import PageHeader from '@/components/PageHeader.vue'
import StatusPill from '@/components/StatusPill.vue'
import { listingApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import {
  LISTING_STATUS_META,
  formatDateTime,
  formatMoney,
  listingStatusLabel,
} from '@/utils/format'

const pageSize = 8
const loading = ref(true)
const errorMessage = ref('')
const listings = ref([])
const total = ref(0)
const page = ref(1)
const statusLoadingId = ref(null)

const editVisible = ref(false)
const editing = ref(null)
const editFormRef = ref(null)
const editSubmitting = ref(false)
const editError = ref('')
const editForm = reactive({
  sale_price: null,
  description: '',
})

const editRules = {
  sale_price: [
    {
      validator: (_rule, value, callback) => {
        if (value === null || value === undefined || value === '') callback(new Error('请输入售价'))
        else if (Number(value) <= 0) callback(new Error('售价必须大于 0'))
        else if (editing.value && Number(value) > Number(editing.value.original_price)) {
          callback(new Error('售价不能超过原价'))
        } else callback()
      },
      trigger: 'change',
    },
  ],
  description: [{ max: 2000, message: '说明最多 2000 个字', trigger: 'blur' }],
}

const editHasChanges = computed(() => {
  if (!editing.value) return false
  const priceChanged = Number(editForm.sale_price) !== Number(editing.value.sale_price)
  const textChanged = (editForm.description || '') !== (editing.value.description || '')
  return priceChanged || textChanged
})

function hasDiscount(item) {
  return Number(item.original_price) > Number(item.sale_price)
}

async function load() {
  loading.value = true
  errorMessage.value = ''
  try {
    const data = await listingApi.mine({ page: page.value, page_size: pageSize })
    listings.value = data.items || []
    total.value = data.total || 0
    if (!listings.value.length && total.value > 0 && page.value > 1) {
      page.value = 1
      await load()
    }
  } catch (error) {
    listings.value = []
    total.value = 0
    errorMessage.value = getErrorMessage(error, '我的挂牌加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function changePage(nextPage) {
  page.value = nextPage
  await load()
}

function openEdit(item) {
  editing.value = item
  editError.value = ''
  editForm.sale_price = Number(item.sale_price)
  editForm.description = item.description || ''
  editVisible.value = true
}

async function saveEdit() {
  if (!editing.value || editSubmitting.value) return
  try {
    await editFormRef.value.validate()
  } catch {
    return
  }
  editSubmitting.value = true
  editError.value = ''
  try {
    await listingApi.update(editing.value.listing_id, {
      version: editing.value.version,
      sale_price: Number(editForm.sale_price).toFixed(2),
      description: (editForm.description || '').trim(),
    })
    editVisible.value = false
    ElMessage.success('挂牌信息已更新')
    await load()
  } catch (error) {
    const message = getErrorMessage(error, '修改失败，请稍后重试')
    editError.value = message
    if (error.code === 'VERSION_CONFLICT' || error.code === 'LISTING_STATE_CONFLICT') {
      editVisible.value = false
      ElMessage.warning('挂牌状态或版本已变化，列表已刷新，请确认后再试')
      await load()
    } else {
      ElMessage.error(message)
    }
  } finally {
    editSubmitting.value = false
  }
}

async function toggleStatus(item) {
  if (statusLoadingId.value) return
  const nextStatus = item.status === 'AVAILABLE' ? 'OFFLINE' : 'AVAILABLE'
  const action = nextStatus === 'OFFLINE' ? '下架' : '上架'
  try {
    await ElMessageBox.confirm(
      nextStatus === 'OFFLINE'
        ? '下架后这本教材不会出现在公开搜索结果里，已有有效预约的情况除外。确定下架吗？'
        : '上架后这本教材会重新出现在公开搜索结果里，等待新的读者预约。确定上架吗？',
      `${action}教材`,
      {
        confirmButtonText: `确定${action}`,
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  statusLoadingId.value = item.listing_id
  try {
    await listingApi.update(item.listing_id, {
      version: item.version,
      status: nextStatus,
    })
    ElMessage.success(`已${action}`)
    await load()
  } catch (error) {
    showActionError(error)
    if (error.code === 'VERSION_CONFLICT' || error.code === 'LISTING_STATE_CONFLICT') {
      await load()
    }
  } finally {
    statusLoadingId.value = null
  }
}

function showActionError(error) {
  ElMessage.error(getErrorMessage(error, '操作失败，请稍后重试'))
}

load()
</script>

<style scoped>
.my-listings-page {
  padding: 44px 0 78px;
}
.publish-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 11px 16px;
  color: #fff8ec;
  font-size: 13px;
  font-weight: 700;
  background: var(--bc-primary);
  border-radius: 999px;
  box-shadow: 0 8px 18px rgba(31, 111, 92, 0.2);
}
.my-list-stack {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.my-listing {
  display: flex;
  align-items: center;
  gap: 21px;
  padding: 15px 20px 15px 15px;
  background: rgba(255, 253, 248, 0.86);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: 0 8px 22px rgba(31, 42, 36, 0.035);
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.my-listing:hover {
  border-color: rgba(31, 111, 92, 0.22);
  box-shadow: 0 13px 30px rgba(31, 42, 36, 0.07);
}
.my-cover {
  display: block;
  flex: none;
  width: 96px;
}
.my-copy {
  flex: 1;
  min-width: 0;
}
.my-topline {
  display: flex;
  align-items: center;
  gap: 9px;
}
.my-course {
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.my-title {
  display: block;
  max-width: 700px;
  margin-top: 6px;
  overflow: hidden;
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 20px;
  font-weight: 700;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.my-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 5px 16px;
  margin-top: 8px;
  color: var(--bc-muted);
  font-size: 11px;
}
.my-description {
  max-width: 720px;
  margin: 8px 0 0;
  overflow: hidden;
  color: var(--bc-muted-light);
  font-size: 12px;
  line-height: 1.6;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.my-side {
  display: flex;
  flex: none;
  flex-direction: column;
  align-items: flex-end;
  gap: 13px;
}
.my-price {
  display: flex;
  align-items: baseline;
  gap: 7px;
}
.my-price strong {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 25px;
  line-height: 1;
}
.my-price s {
  color: var(--bc-muted-light);
  font-size: 11px;
}
.my-actions {
  display: flex;
  align-items: center;
  gap: 1px;
}
.my-actions .el-button {
  margin-left: 0;
  padding-inline: 7px;
  font-size: 12px;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 28px;
}
.empty-publish {
  display: inline-flex;
  padding: 10px 17px;
  color: #fff8ec;
  font-size: 13px;
  font-weight: 700;
  background: var(--bc-primary);
  border-radius: 999px;
}
.my-listing-skeleton {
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
  width: 96px;
  aspect-ratio: 3 / 4;
  border-radius: 10px;
  background: linear-gradient(110deg, #e6e1d7 25%, #f4f0e7 38%, #e6e1d7 55%);
  background-size: 300% 100%;
  animation: my-shine 1.5s ease infinite;
}
.skeleton-body {
  flex: 1;
}
.skeleton-line {
  height: 13px;
  margin-bottom: 12px;
  background: #e8e3d9;
  border-radius: 6px;
  animation: my-shine 1.5s ease infinite;
}
.skeleton-line--short {
  width: 20%;
  height: 9px;
}
.skeleton-line--title {
  width: 62%;
  height: 24px;
}
.skeleton-line--medium {
  width: 40%;
}
@keyframes my-shine {
  to {
    background-position: -300% 0;
  }
}
.retry-button {
  margin-top: 8px;
}
.edit-form :deep(.el-form-item) {
  margin-bottom: 17px;
}
.edit-book {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 14px;
  margin-bottom: 19px;
  color: var(--bc-muted);
  font-size: 12px;
  background: var(--bc-primary-soft);
  border-radius: 11px;
}
.edit-book-title {
  color: var(--bc-ink);
  font-family: var(--bc-font-heading);
  font-size: 16px;
  font-weight: 700;
}
.edit-error {
  padding: 10px 12px;
  margin-bottom: 13px;
  color: var(--bc-danger);
  font-size: 12px;
  background: #faecea;
  border-radius: 9px;
}
.edit-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.7;
}
.edit-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-primary);
}
@media (max-width: 860px) {
  .my-listing {
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 14px;
  }
  .my-copy {
    flex-basis: calc(100% - 110px);
  }
  .my-side {
    flex-basis: 100%;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    padding-top: 12px;
    border-top: 1px solid var(--bc-border);
  }
}
@media (max-width: 560px) {
  .my-listings-page {
    padding-top: 30px;
  }
  .my-listing {
    padding: 13px;
    gap: 13px;
  }
  .my-cover {
    width: 82px;
  }
  .my-copy {
    flex-basis: calc(100% - 95px);
  }
  .my-title {
    font-size: 17px;
  }
  .my-meta span:nth-child(n + 3) {
    display: none;
  }
  .my-description {
    display: none;
  }
  .my-side {
    flex-wrap: wrap;
  }
  .my-actions {
    flex-wrap: wrap;
  }
}
</style>
