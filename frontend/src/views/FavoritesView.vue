<template>
  <div class="favorites-page">
    <div class="container">
      <PageHeader
        eyebrow="SAVED FOR LATER"
        title="我的收藏"
        description="先收藏，再慢慢决定。收藏关系是用户与挂牌之间的多对多关联，重复收藏不会产生额外记录。"
      >
        <template #actions>
          <router-link class="browse-link" to="/">继续找教材</router-link>
        </template>
      </PageHeader>

      <div v-if="loading" class="favorite-grid" aria-label="正在加载收藏">
        <div v-for="index in 4" :key="index" class="favorite-skeleton">
          <div class="skeleton-cover"></div>
          <div class="skeleton-line skeleton-line--short"></div>
          <div class="skeleton-line"></div>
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
        <div class="favorite-grid">
          <div v-for="item in listings" :key="item.listing_id" class="favorite-item">
            <ListingCard :listing="item" />
            <el-tooltip content="取消收藏" placement="left">
              <button
                type="button"
                class="remove-favorite"
                :aria-label="`取消收藏《${item.title}》`"
                :disabled="removingId === item.listing_id"
                @click="remove(item)"
              >
                <el-icon><StarFilled /></el-icon>
              </button>
            </el-tooltip>
          </div>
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
        title="还没有收藏任何教材"
        description="在教材详情页点一下收藏，它就会出现在这里。先放进来，再慢慢比较成色和价格。"
      >
        <router-link class="empty-browse" to="/">去找一本教材</router-link>
      </EmptyState>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { StarFilled } from '@element-plus/icons-vue'
import EmptyState from '@/components/EmptyState.vue'
import ListingCard from '@/components/ListingCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import { listingApi } from '@/api'
import { getErrorMessage } from '@/api/http'

const pageSize = 8
const loading = ref(true)
const errorMessage = ref('')
const listings = ref([])
const total = ref(0)
const page = ref(1)
const removingId = ref(null)

async function load() {
  loading.value = true
  errorMessage.value = ''
  try {
    const data = await listingApi.favorites({ page: page.value, page_size: pageSize })
    listings.value = data.items || []
    total.value = data.total || 0
    if (!listings.value.length && total.value > 0 && page.value > 1) {
      page.value -= 1
      await load()
    }
  } catch (error) {
    listings.value = []
    total.value = 0
    errorMessage.value = getErrorMessage(error, '收藏列表加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function changePage(nextPage) {
  page.value = nextPage
  await load()
}

async function remove(item) {
  if (removingId.value) return
  removingId.value = item.listing_id
  try {
    await listingApi.removeFavorite(item.listing_id)
    ElMessage.success('已取消收藏')
    await load()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '取消收藏失败，请稍后重试'))
  } finally {
    removingId.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.favorites-page {
  padding: 44px 0 78px;
}
.browse-link {
  color: var(--bc-primary);
  font-size: 13px;
  font-weight: 700;
}
.favorite-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 22px;
}
.favorite-item {
  position: relative;
  min-width: 0;
}
.remove-favorite {
  position: absolute;
  top: 21px;
  right: 21px;
  z-index: 2;
  display: grid;
  place-items: center;
  width: 31px;
  height: 31px;
  color: #ad691f;
  font-size: 15px;
  background: rgba(255, 253, 248, 0.92);
  border: 1px solid rgba(170, 101, 31, 0.16);
  border-radius: 50%;
  box-shadow: 0 5px 15px rgba(31, 42, 36, 0.12);
  cursor: pointer;
  transition: transform 0.2s ease, background 0.2s ease;
}
.remove-favorite:hover {
  background: #fff;
  transform: scale(1.08);
}
.remove-favorite:disabled {
  opacity: 0.55;
  cursor: wait;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 32px;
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
.retry-button {
  margin-top: 8px;
}
.favorite-skeleton {
  padding: 10px;
  background: rgba(255, 253, 248, 0.62);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
}
.skeleton-cover {
  aspect-ratio: 3 / 4;
  border-radius: 14px;
  background: linear-gradient(110deg, #e6e1d7 25%, #f4f0e7 38%, #e6e1d7 55%);
  background-size: 300% 100%;
  animation: favorite-shine 1.5s ease infinite;
}
.skeleton-line {
  width: 72%;
  height: 12px;
  margin: 15px 5px 0;
  background: #e8e3d9;
  border-radius: 6px;
  animation: favorite-shine 1.5s ease infinite;
}
.skeleton-line--short {
  width: 38%;
  height: 9px;
  margin-top: 17px;
}
@keyframes favorite-shine {
  to {
    background-position: -300% 0;
  }
}
@media (max-width: 1100px) {
  .favorite-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 820px) {
  .favorite-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 15px;
  }
}
@media (max-width: 520px) {
  .favorites-page {
    padding-top: 30px;
  }
  .favorite-grid {
    grid-template-columns: 1fr;
  }
  .remove-favorite {
    top: 18px;
    right: 18px;
  }
}
</style>
