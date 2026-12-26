<template>
  <header class="page-heading">
    <div class="page-heading-copy">
      <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
      <h1>{{ title }}</h1>
      <p v-if="description" class="page-heading-desc">{{ description }}</p>
    </div>
    <div v-if="$slots.actions" class="page-heading-actions">
      <slot name="actions" />
    </div>
  </header>
</template>

<script setup>
defineProps({
  eyebrow: { type: String, default: '' },
  title: { type: String, required: true },
  description: { type: String, default: '' },
})
</script>

<style scoped>
.page-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
  margin-bottom: 28px;
}
.page-heading-copy {
  max-width: 760px;
}
h1 {
  margin: 8px 0 0;
  font-family: var(--bc-font-heading);
  font-size: clamp(30px, 4vw, 48px);
  line-height: 1.16;
  letter-spacing: -0.02em;
  color: var(--bc-ink);
}
.page-heading-desc {
  margin: 14px 0 0;
  color: var(--bc-muted);
  font-size: 15px;
  line-height: 1.85;
}
.page-heading-actions {
  display: flex;
  flex: none;
  align-items: center;
  gap: 10px;
}
@media (max-width: 720px) {
  .page-heading {
    align-items: flex-start;
    flex-direction: column;
    gap: 16px;
    margin-bottom: 22px;
  }
  .page-heading-actions {
    width: 100%;
  }
}
</style>
