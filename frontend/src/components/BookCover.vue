<template>
  <div class="book-cover" :class="[`tone-${tone}`, `size-${size}`]" role="img" :aria-label="`${title || '教材'} 封面`">
    <img
      v-if="showImage"
      class="cover-image"
      :src="imageSource"
      :alt="`${title || '教材'} 封面`"
      loading="lazy"
      @error="imageFailed = true"
    />
    <div v-else class="cover-art">
      <span class="cover-kicker">BOOKCYCLE</span>
      <strong class="cover-title">{{ shortTitle }}</strong>
      <span class="cover-initials" aria-hidden="true">{{ initials }}</span>
      <span class="cover-author">{{ author || '校园教材' }}</span>
      <span class="cover-rule" aria-hidden="true"></span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { resolveAssetUrl } from '@/api/http'
import { bookInitials, coverTone, shortBookTitle } from '@/utils/format'

const props = defineProps({
  title: { type: String, default: '校园教材' },
  author: { type: String, default: '' },
  coverUrl: { type: String, default: '' },
  size: { type: String, default: 'md' },
})

const imageFailed = ref(false)
const tone = computed(() => coverTone(`${props.title}${props.author}`))
const shortTitle = computed(() => shortBookTitle(props.title))
const initials = computed(() => bookInitials(props.title))
const imageSource = computed(() => resolveAssetUrl(props.coverUrl))

const isDemoPlaceholder = computed(() => /^\/uploads\/demo\//.test(props.coverUrl || ''))
const showImage = computed(() => Boolean(props.coverUrl) && !imageFailed.value && !isDemoPlaceholder.value)

watch(
  () => props.coverUrl,
  () => {
    imageFailed.value = false
  },
)
</script>

<style scoped>
.book-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  overflow: hidden;
  border-radius: 14px;
  color: #fff8ec;
  background: var(--cover-bg);
  box-shadow:
    inset 0 0 0 1px rgba(255, 255, 255, 0.16),
    0 18px 35px rgba(31, 42, 36, 0.16);
  isolation: isolate;
}
.book-cover::before {
  content: '';
  position: absolute;
  inset: 0;
  z-index: 1;
  background:
    linear-gradient(90deg, rgba(0, 0, 0, 0.2) 0, rgba(255, 255, 255, 0.14) 5%, rgba(0, 0, 0, 0.05) 8%, transparent 16%),
    radial-gradient(circle at 85% 12%, rgba(255, 255, 255, 0.18), transparent 34%),
    radial-gradient(circle at 10% 100%, rgba(0, 0, 0, 0.14), transparent 40%);
  pointer-events: none;
}
.cover-art {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 16px 16px 14px 22px;
}
.cover-kicker {
  font-family: 'Segoe UI', sans-serif;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.18em;
  opacity: 0.68;
}
.cover-title {
  max-width: 92%;
  margin-top: 14px;
  font-family: var(--bc-font-heading);
  font-weight: 700;
  line-height: 1.35;
  letter-spacing: 0.02em;
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
}
.cover-initials {
  position: absolute;
  right: 10px;
  bottom: 26px;
  z-index: -1;
  font-family: var(--bc-font-heading);
  font-size: 56px;
  font-weight: 700;
  line-height: 1;
  color: rgba(255, 248, 236, 0.15);
  white-space: nowrap;
}
.cover-author {
  margin-top: auto;
  font-size: 11px;
  line-height: 1.4;
  opacity: 0.78;
  padding-right: 8px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.cover-rule {
  width: 22px;
  height: 2px;
  margin-top: 10px;
  border-radius: 2px;
  background: #ddb46e;
}
.cover-image {
  position: relative;
  z-index: 2;
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.size-sm .cover-art {
  padding: 12px 10px 10px 15px;
}
.size-sm .cover-kicker {
  display: none;
}
.size-sm .cover-title {
  margin-top: 0;
  font-size: 12px;
  -webkit-line-clamp: 2;
}
.size-sm .cover-initials {
  font-size: 34px;
  right: 6px;
  bottom: 20px;
}
.size-sm .cover-author {
  font-size: 9px;
}
.size-sm .cover-rule {
  margin-top: 6px;
}
.size-md .cover-title {
  font-size: 18px;
}
.size-lg .cover-art {
  padding: 24px 24px 22px 34px;
}
.size-lg .cover-title {
  margin-top: 22px;
  font-size: 28px;
  -webkit-line-clamp: 4;
}
.size-lg .cover-initials {
  font-size: 92px;
  right: 18px;
  bottom: 50px;
}
.size-lg .cover-author {
  font-size: 13px;
}
.tone-sage {
  --cover-bg: linear-gradient(145deg, #346b5c, #173e35);
}
.tone-clay {
  --cover-bg: linear-gradient(145deg, #a7684d, #6e392c);
}
.tone-ink {
  --cover-bg: linear-gradient(145deg, #40526a, #1d2a3a);
}
.tone-mustard {
  --cover-bg: linear-gradient(145deg, #c08738, #86571d);
}
.tone-plum {
  --cover-bg: linear-gradient(145deg, #815777, #4d2d46);
}
.tone-ocean {
  --cover-bg: linear-gradient(145deg, #3d788c, #1d4a59);
}
.tone-moss {
  --cover-bg: linear-gradient(145deg, #687548, #3d4b2b);
}
</style>
