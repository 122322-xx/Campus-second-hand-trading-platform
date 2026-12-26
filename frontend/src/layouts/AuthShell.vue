<template>
  <div class="auth-shell">
    <section class="auth-art">
      <div class="art-ring art-ring--one"></div>
      <div class="art-ring art-ring--two"></div>
      <div class="art-glow"></div>
      <router-link class="auth-brand" to="/" aria-label="书循环首页">
        <BrandMark :size="42" />
        <span class="auth-brand-copy">
          <strong>书循环</strong>
          <small>Campus Book Cycle</small>
        </span>
      </router-link>

      <div class="auth-art-copy">
        <p class="auth-kicker">A SECOND CHAPTER</p>
        <h1>让教材在校园里，<br /><em>多走一程。</em></h1>
        <p class="auth-art-desc">
          把读完的教材，交给下一位正好需要它的人。一次线上预约，一场线下见面，一本教材的下一章由此开始。
        </p>
      </div>

      <div class="auth-steps" aria-label="书循环流程">
        <span><b>01</b> 发布教材</span>
        <i></i>
        <span><b>02</b> 预约见面</span>
        <i></i>
        <span><b>03</b> 完成评价</span>
      </div>

      <div class="auth-footnote">
        <span>线上预约</span>
        <span>线下见面</span>
        <span>不接真实支付</span>
      </div>
    </section>

    <section class="auth-form-area">
      <div class="auth-mobile-brand">
        <router-link class="auth-brand" to="/" aria-label="书循环首页">
          <BrandMark :size="38" />
          <span class="auth-brand-copy">
            <strong>书循环</strong>
            <small>Campus Book Cycle</small>
          </span>
        </router-link>
      </div>
      <div class="auth-form-card">
        <div class="auth-form-top">
          <router-link class="auth-back" to="/">
            <el-icon><ArrowLeft /></el-icon>
            返回找教材
          </router-link>
        </div>
        <p class="eyebrow">{{ eyebrow }}</p>
        <h2>{{ title }}</h2>
        <p v-if="subtitle" class="auth-subtitle">{{ subtitle }}</p>
        <slot />
      </div>
    </section>
  </div>
</template>

<script setup>
import { ArrowLeft } from '@element-plus/icons-vue'
import BrandMark from '@/components/BrandMark.vue'

defineProps({
  eyebrow: { type: String, default: '' },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})
</script>

<style scoped>
.auth-shell {
  display: grid;
  grid-template-columns: minmax(420px, 0.95fr) minmax(480px, 1.05fr);
  min-height: 100vh;
  background: var(--bc-paper);
}
.auth-art {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 42px 56px 40px;
  overflow: hidden;
  color: #fff8ec;
  background:
    linear-gradient(145deg, rgba(8, 34, 27, 0.25), transparent 55%),
    linear-gradient(135deg, #1d5749, #143d34 62%, #102f29);
}
.art-ring {
  position: absolute;
  border: 1px solid rgba(255, 248, 236, 0.17);
  border-radius: 50%;
  pointer-events: none;
}
.art-ring--one {
  top: -150px;
  right: -150px;
  width: 520px;
  height: 520px;
}
.art-ring--two {
  right: 20px;
  bottom: -180px;
  width: 420px;
  height: 420px;
  border-color: rgba(214, 170, 107, 0.23);
}
.art-glow {
  position: absolute;
  top: 38%;
  left: -140px;
  width: 400px;
  height: 400px;
  background: radial-gradient(circle, rgba(214, 154, 78, 0.16), transparent 67%);
  pointer-events: none;
}
.auth-brand {
  position: relative;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  color: inherit;
}
.auth-brand-copy {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}
.auth-brand-copy strong {
  font-family: var(--bc-font-heading);
  font-size: 24px;
  letter-spacing: 0.09em;
}
.auth-brand-copy small {
  margin-top: 6px;
  color: rgba(255, 248, 236, 0.56);
  font-family: 'Segoe UI', sans-serif;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}
.auth-art-copy {
  position: relative;
  z-index: 2;
  max-width: 500px;
  margin-top: auto;
  padding-top: 80px;
}
.auth-kicker {
  margin: 0 0 18px;
  color: #d9ab6e;
  font-family: 'Segoe UI', sans-serif;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.25em;
}
.auth-art h1 {
  margin: 0;
  font-family: var(--bc-font-heading);
  font-size: clamp(36px, 4.5vw, 62px);
  font-weight: 700;
  line-height: 1.28;
  letter-spacing: -0.02em;
}
.auth-art h1 em {
  color: #ddb46e;
  font-style: normal;
}
.auth-art-desc {
  max-width: 400px;
  margin: 26px 0 0;
  color: rgba(255, 248, 236, 0.7);
  font-size: 14px;
  line-height: 2;
}
.auth-steps {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 58px;
  color: rgba(255, 248, 236, 0.7);
  font-size: 12px;
}
.auth-steps b {
  margin-right: 4px;
  color: #ddb46e;
  font-family: 'Segoe UI', sans-serif;
  font-size: 10px;
  letter-spacing: 0.05em;
}
.auth-steps i {
  display: block;
  width: 26px;
  height: 1px;
  background: rgba(255, 248, 236, 0.25);
}
.auth-footnote {
  position: relative;
  z-index: 2;
  display: flex;
  gap: 20px;
  margin-top: 38px;
  color: rgba(255, 248, 236, 0.46);
  font-size: 11px;
  letter-spacing: 0.04em;
}
.auth-footnote span {
  position: relative;
}
.auth-footnote span + span::before {
  content: '·';
  position: absolute;
  left: -12px;
}
.auth-form-area {
  display: grid;
  place-items: center;
  padding: 44px 46px;
  background:
    radial-gradient(700px 420px at 100% 0%, rgba(214, 154, 78, 0.11), transparent 68%),
    var(--bc-paper);
}
.auth-form-card {
  width: min(100%, 440px);
  animation: auth-rise 0.45s ease both;
}
.auth-mobile-brand {
  display: none;
}
.auth-form-top {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 38px;
}
.auth-back {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--bc-muted);
  font-size: 12px;
  transition: color 0.2s ease;
}
.auth-back:hover {
  color: var(--bc-primary);
}
.auth-form-card h2 {
  margin: 0;
  font-size: clamp(28px, 3vw, 38px);
  line-height: 1.25;
  color: var(--bc-ink);
}
.auth-subtitle {
  margin: 14px 0 28px;
  color: var(--bc-muted);
  font-size: 14px;
  line-height: 1.8;
}
@keyframes auth-rise {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
@media (max-width: 980px) {
  .auth-shell {
    display: block;
  }
  .auth-art {
    display: none;
  }
  .auth-form-area {
    min-height: 100vh;
    align-content: start;
    padding: 28px 24px 48px;
  }
  .auth-form-card {
    width: min(100%, 460px);
    margin: 0 auto;
  }
  .auth-form-top {
    display: none;
  }
  .auth-mobile-brand {
    display: block;
    margin-bottom: 52px;
  }
  .auth-mobile-brand .auth-brand {
    color: var(--bc-ink);
  }
  .auth-mobile-brand .auth-brand-copy small {
    color: var(--bc-muted-light);
  }
}
@media (max-width: 560px) {
  .auth-form-area {
    padding-inline: 18px;
  }
  .auth-mobile-brand {
    margin-bottom: 40px;
  }
}
</style>
