<template>
  <span class="brand-mark" :style="{ width: `${size}px`, height: `${size}px` }" aria-hidden="true">
    <svg viewBox="0 0 64 64" focusable="false">
      <rect width="64" height="64" rx="16" fill="currentColor" />
      <path d="M16 18.5c7.4-2.4 13.6-1.2 18 2.9v27c-4.4-3.5-10.6-4.3-18-2V18.5Z" fill="#f5eee0" />
      <path d="M48 18.5c-7.4-2.4-13.6-1.2-18 2.9v27c4.4-3.5 10.6-4.3 18-2V18.5Z" fill="#fff9ee" />
      <path d="M34 21.4v27" stroke="#d6a253" stroke-width="2.6" stroke-linecap="round" />
      <path
        d="M20 26.5c4.1-.8 7.8-.3 10.8 1.5M20 32.4c4.1-.8 7.8-.3 10.8 1.5M44 26.5c-4.1-.8-7.8-.3-10.8 1.5"
        fill="none"
        stroke="#8aa89f"
        stroke-width="2"
        stroke-linecap="round"
      />
    </svg>
  </span>
</template>

<script setup>
defineProps({
  size: { type: [Number, String], default: 36 },
})
</script>

<style scoped>
.brand-mark {
  display: inline-flex;
  flex: none;
  color: var(--bc-primary);
  filter: drop-shadow(0 8px 16px rgba(31, 111, 92, 0.18));
}
.brand-mark svg {
  display: block;
  width: 100%;
  height: 100%;
}
</style>
