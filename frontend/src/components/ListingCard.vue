<template>
  <router-link
    class="listing-card"
    :to="{ name: 'listing-detail', params: { id: listing.listing_id } }"
    :aria-label="`查看教材：${listing.title}`"
  >
    <div class="listing-cover">
      <BookCover :title="listing.title" :author="listing.author" :cover-url="listing.cover_url" />
      <span v-if="listing.status && listing.status !== 'AVAILABLE'" class="status-flag">
        <StatusPill :label="listingStatusLabel(listing.status)" :tone="LISTING_STATUS_META[listing.status]?.tone" />
      </span>
    </div>
    <div class="listing-body">
      <div class="listing-topline">
        <span class="listing-course">{{ listing.course_code }} · {{ listing.course_name }}</span>
        <span class="condition-pill" :class="`cond-${conditionTone(listing.condition_grade)}`">
          {{ conditionLabel(listing.condition_grade) }}
        </span>
      </div>
      <h3>{{ listing.title }}</h3>
      <p class="listing-author">{{ listing.author }}</p>
      <div class="listing-bottom">
        <div class="price-block">
          <strong>{{ formatMoney(listing.sale_price) }}</strong>
          <s v-if="hasDiscount">{{ formatMoney(listing.original_price) }}</s>
        </div>
        <span class="listing-campus">
          <el-icon><Location /></el-icon>
          {{ listing.campus }}
        </span>
      </div>
      <div class="listing-foot">
        <span class="seller-name">
          <el-icon><User /></el-icon>
          {{ listing.seller_nickname || '校园卖家' }}
        </span>
        <span class="listing-date">{{ formatDate(listing.created_at).slice(5) }}</span>
      </div>
    </div>
  </router-link>
</template>

<script setup>
import { computed } from 'vue'
import { Location, User } from '@element-plus/icons-vue'
import BookCover from './BookCover.vue'
import StatusPill from './StatusPill.vue'
import {
  LISTING_STATUS_META,
  conditionLabel,
  conditionTone,
  formatDate,
  formatMoney,
  listingStatusLabel,
} from '@/utils/format'

const props = defineProps({
  listing: { type: Object, required: true },
})

const hasDiscount = computed(
  () => Number(props.listing.original_price) > Number(props.listing.sale_price),
)
</script>

<style scoped>
.listing-card {
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 10px;
  overflow: hidden;
  color: inherit;
  text-decoration: none;
  background: var(--bc-surface);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: 0 8px 24px rgba(31, 42, 36, 0.035);
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease,
    border-color 0.25s ease;
}
.listing-card:hover {
  transform: translateY(-5px);
  border-color: rgba(31, 111, 92, 0.26);
  box-shadow: 0 22px 44px rgba(31, 42, 36, 0.11);
}
.listing-cover {
  position: relative;
  transition: transform 0.35s ease;
}
.listing-card:hover .listing-cover {
  transform: rotate(-1.2deg);
}
.listing-card:hover :deep(.book-cover) {
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.2),
    0 22px 38px rgba(31, 42, 36, 0.24);
}
.status-flag {
  position: absolute;
  top: 10px;
  right: 10px;
}
.listing-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  padding: 14px 5px 4px;
}
.listing-topline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  min-height: 24px;
}
.listing-course {
  min-width: 0;
  overflow: hidden;
  color: var(--bc-primary);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.condition-pill {
  flex: none;
  padding: 4px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
  color: var(--cond-color);
  background: var(--cond-bg);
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
h3 {
  margin: 10px 0 0;
  font-family: var(--bc-font-heading);
  font-size: 19px;
  font-weight: 700;
  line-height: 1.35;
  color: var(--bc-ink);
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  min-height: 2.7em;
}
.listing-author {
  margin: 6px 0 0;
  overflow: hidden;
  color: var(--bc-muted);
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.listing-bottom {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  margin-top: 18px;
}
.price-block {
  display: flex;
  align-items: baseline;
  gap: 7px;
  min-width: 0;
}
.price-block strong {
  font-family: var(--bc-font-heading);
  font-size: 22px;
  line-height: 1;
  color: var(--bc-accent-strong);
  white-space: nowrap;
}
.price-block s {
  color: #9b9f97;
  font-size: 11px;
  white-space: nowrap;
}
.listing-campus,
.listing-foot span {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.listing-campus {
  color: var(--bc-muted);
  font-size: 12px;
  white-space: nowrap;
}
.listing-campus .el-icon {
  color: var(--bc-primary);
}
.listing-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 14px;
  padding-top: 11px;
  color: #7d8781;
  font-size: 11px;
  border-top: 1px solid rgba(31, 42, 36, 0.08);
}
.seller-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.listing-date {
  flex: none;
}
</style>
