<template>
  <div class="not-found-page">
    <div class="not-found-card">
      <div class="error-art" aria-hidden="true">
        <span class="art-number">404</span>
        <div class="art-book art-book--one"></div>
        <div class="art-book art-book--two"></div>
        <div class="art-book art-book--three"></div>
      </div>
      <p class="eyebrow">LOST BETWEEN SHELVES</p>
      <h1>这一页，像一本被放错书架的教材</h1>
      <p class="not-found-copy">
        链接可能已经过期，或者页码写错了。回到书循环，继续找教材、看订单，或者去数据洞察看看行情。
      </p>
      <div class="not-found-actions">
        <router-link class="primary-link" to="/">回到找教材</router-link>
        <router-link class="secondary-link" to="/insights">看看数据洞察</router-link>
      </div>
      <div class="not-found-mark">
        <BrandMark :size="28" />
        <span>书循环 · 校园二手教材预约与循环平台</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import BrandMark from '@/components/BrandMark.vue'
</script>

<style scoped>
.not-found-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 68vh;
  padding: 48px 24px 75px;
}
.not-found-card {
  max-width: 620px;
  text-align: center;
}
.error-art {
  position: relative;
  width: 270px;
  height: 170px;
  margin: 0 auto 30px;
}
.art-number {
  position: absolute;
  top: 10px;
  left: 50%;
  color: rgba(31, 111, 92, 0.12);
  font-family: Georgia, serif;
  font-size: 136px;
  line-height: 1;
  transform: translateX(-50%);
}
.art-book {
  position: absolute;
  bottom: 4px;
  width: 73px;
  height: 98px;
  border-radius: 7px 9px 9px 7px;
  box-shadow: 0 15px 28px rgba(31, 42, 36, 0.17);
}
.art-book::before {
  content: '';
  position: absolute;
  top: 15px;
  left: 12px;
  width: 45px;
  height: 1px;
  background: rgba(255, 248, 236, 0.46);
  box-shadow: 0 8px 0 rgba(255, 248, 236, 0.3), 0 16px 0 rgba(255, 248, 236, 0.2);
}
.art-book--one {
  left: 50px;
  background: linear-gradient(145deg, #cf9a5e, #9c6d3b);
  transform: rotate(-12deg);
}
.art-book--two {
  left: 104px;
  z-index: 2;
  background: linear-gradient(145deg, #2d7a66, #17483c);
  transform: rotate(4deg);
}
.art-book--three {
  left: 158px;
  background: linear-gradient(145deg, #caa15f, #a57535);
  transform: rotate(13deg);
}
.not-found-card .eyebrow {
  margin-bottom: 8px;
}
.not-found-card h1 {
  margin: 0;
  font-size: clamp(30px, 5vw, 45px);
  line-height: 1.25;
  letter-spacing: -0.03em;
}
.not-found-copy {
  max-width: 470px;
  margin: 16px auto 0;
  color: var(--bc-muted);
  font-size: 13px;
  line-height: 1.9;
}
.not-found-actions {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 9px;
  margin-top: 26px;
}
.primary-link,
.secondary-link {
  padding: 11px 18px;
  font-size: 12.5px;
  font-weight: 700;
  border-radius: 999px;
}
.primary-link {
  color: #fff8ec;
  background: var(--bc-primary);
  box-shadow: 0 9px 20px rgba(31, 111, 92, 0.19);
}
.secondary-link {
  color: var(--bc-primary);
  background: rgba(255, 253, 248, 0.66);
  border: 1px solid rgba(31, 111, 92, 0.18);
}
.not-found-mark {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 43px;
  color: var(--bc-muted-light);
  font-size: 10px;
}
</style>
