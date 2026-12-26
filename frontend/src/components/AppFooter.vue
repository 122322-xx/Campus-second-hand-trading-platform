<template>
  <footer class="site-footer">
    <div class="container footer-main">
      <div class="footer-brand">
        <router-link class="brand" to="/" aria-label="书循环首页">
          <BrandMark :size="34" />
          <span class="brand-copy">
            <strong>书循环</strong>
            <small>Campus Book Cycle</small>
          </span>
        </router-link>
        <p>让教材在校园里多走一程。线上预约，线下见面，不接真实支付。</p>
      </div>
      <div class="footer-col">
        <span class="footer-label">探索</span>
        <router-link to="/">找教材</router-link>
        <router-link to="/insights">数据洞察</router-link>
        <router-link v-if="showStudentLinks" to="/ai">AI 估价</router-link>
      </div>
      <div class="footer-col">
        <span class="footer-label">{{ accountTitle }}</span>
        <router-link v-for="link in accountLinks" :key="link.to" :to="link.to">{{ link.label }}</router-link>
      </div>
      <div class="footer-col footer-note">
        <span class="footer-label">数据来自</span>
        <span>公开挂牌与统计视图</span>
        <span>MySQL · FastAPI · Vue 3</span>
        <span>数据库系统综合实验</span>
      </div>
    </div>
    <div class="container footer-bottom">
      <span>© {{ year }} 书循环 · 四人组项目</span>
      <span>每一本教材，都值得下一位读者。</span>
    </div>
  </footer>
</template>

<script setup>
import { computed } from 'vue'
import BrandMark from './BrandMark.vue'
import { useAuth } from '@/stores/auth'

const auth = useAuth()
const year = new Date().getFullYear()

// Guests keep the student links as a login prompt; auditors (who may carry STUDENT
// in the seed but are rejected by backend Student endpoints) get read-only account links.
const showStudentLinks = computed(() => !auth.isAuthenticated() || auth.isStudent.value)

const accountTitle = computed(() => (showStudentLinks.value ? '我的书循环' : '账号与验收'))
const accountLinks = computed(() => {
  if (showStudentLinks.value) {
    return [
      { to: '/orders', label: '我的订单' },
      { to: '/my-listings', label: '我的挂牌' },
      { to: '/favorites', label: '我的收藏' },
    ]
  }
  return [
    { to: '/admin', label: '验收中心' },
    { to: '/profile', label: '个人资料' },
  ]
})
</script>

<style scoped>
.site-footer {
  margin-top: 40px;
  padding: 54px 0 24px;
  color: #dbe7e0;
  background:
    radial-gradient(600px 300px at 90% 0%, rgba(214, 154, 78, 0.14), transparent 70%),
    #173d34;
}
.footer-main {
  display: grid;
  grid-template-columns: 1.6fr repeat(3, 1fr);
  gap: 40px;
  padding-bottom: 38px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: #fff8ec;
}
.brand-copy {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}
.brand-copy strong {
  font-family: var(--bc-font-heading);
  font-size: 20px;
  letter-spacing: 0.08em;
}
.brand-copy small {
  margin-top: 5px;
  color: rgba(219, 231, 224, 0.58);
  font-family: 'Segoe UI', sans-serif;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.15em;
  text-transform: uppercase;
}
.footer-brand p {
  max-width: 300px;
  margin: 18px 0 0;
  color: rgba(219, 231, 224, 0.7);
  font-size: 13px;
  line-height: 1.9;
}
.footer-col {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
  font-size: 13px;
}
.footer-col a,
.footer-note span:not(.footer-label) {
  color: rgba(219, 231, 224, 0.7);
  transition: color 0.2s ease;
}
.footer-col a:hover {
  color: #fff8ec;
}
.footer-label {
  margin-bottom: 4px;
  color: #d6aa6b;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.1em;
}
.footer-bottom {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding-top: 20px;
  color: rgba(219, 231, 224, 0.48);
  font-size: 11px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}
@media (max-width: 900px) {
  .footer-main {
    grid-template-columns: 1fr 1fr;
  }
  .footer-brand {
    grid-column: 1 / -1;
  }
}
@media (max-width: 560px) {
  .site-footer {
    padding-top: 40px;
  }
  .footer-main {
    grid-template-columns: 1fr 1fr;
    gap: 28px 20px;
  }
  .footer-note {
    grid-column: 1 / -1;
  }
  .footer-bottom {
    flex-direction: column;
    gap: 6px;
  }
}
</style>
