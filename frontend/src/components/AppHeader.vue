<template>
  <header class="site-header">
    <div class="container header-inner">
      <router-link class="brand" to="/" aria-label="书循环首页">
        <BrandMark :size="38" />
        <span class="brand-copy">
          <strong>书循环</strong>
          <small>Campus Book Cycle</small>
        </span>
      </router-link>

      <nav class="desktop-nav" aria-label="主导航">
        <router-link
          v-for="link in navLinks"
          :key="link.to"
          :to="link.to"
          class="nav-link"
          :class="{ 'is-active': isActive(link) }"
        >
          {{ link.label }}
        </router-link>
      </nav>

      <div class="header-actions">
        <router-link v-if="canPublish" class="publish-cta" to="/publish">
          <el-icon><Plus /></el-icon>
          <span>发布教材</span>
        </router-link>

        <template v-if="isLoggedIn">
          <el-dropdown trigger="click" @command="handleCommand">
            <button class="user-chip" type="button" aria-label="打开账号菜单">
              <span class="user-avatar">{{ userInitial }}</span>
              <span class="user-meta">
                <strong>{{ userName }}</strong>
                <small>{{ roleText }}</small>
              </span>
              <el-icon class="user-arrow"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item v-for="item in userMenu" :key="item.command" :command="item.command" :divided="item.divided">
                  <el-icon><component :is="item.icon" /></el-icon>
                  {{ item.label }}
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <router-link class="login-link" :to="loginRoute">登录</router-link>
          <router-link class="register-link" to="/register">注册</router-link>
        </template>

        <button
          class="menu-button"
          type="button"
          aria-label="打开导航菜单"
          :aria-expanded="menuOpen"
          @click="menuOpen = true"
        >
          <el-icon :size="22"><Menu /></el-icon>
        </button>
      </div>
    </div>
  </header>

  <Teleport to="body">
    <Transition name="mobile-menu">
      <div
        v-if="menuOpen"
        class="mobile-menu-layer"
        role="dialog"
        aria-modal="true"
        aria-label="站点导航"
        @click.self="menuOpen = false"
      >
        <aside class="mobile-menu-panel">
          <div class="mobile-menu-head">
            <router-link class="brand" to="/" @click="menuOpen = false">
              <BrandMark :size="34" />
              <span class="brand-copy">
                <strong>书循环</strong>
                <small>Campus Book Cycle</small>
              </span>
            </router-link>
            <button class="mobile-close" type="button" aria-label="关闭导航菜单" @click="menuOpen = false">
              <el-icon :size="22"><Close /></el-icon>
            </button>
          </div>

          <div v-if="isLoggedIn" class="mobile-user-card">
            <span class="user-avatar user-avatar--large">{{ userInitial }}</span>
            <div>
              <strong>{{ userName }}</strong>
              <span>{{ roleText }} · 已登录</span>
            </div>
          </div>
          <div v-else class="mobile-guest-card">
            <strong>还没有书循环账号？</strong>
            <p>登录后可以发布教材、预约和评价。</p>
          </div>

          <nav class="mobile-nav" aria-label="移动端主导航">
            <router-link
              v-for="link in navLinks"
              :key="link.to"
              :to="link.to"
              class="mobile-nav-link"
              :class="{ 'is-active': isActive(link) }"
              @click="menuOpen = false"
            >
              <span>{{ link.label }}</span>
              <el-icon><ArrowRight /></el-icon>
            </router-link>
          </nav>

          <div v-if="isLoggedIn" class="mobile-account-group">
            <p class="mobile-group-label">我的书循环</p>
            <button
              v-for="item in mobileAccountLinks"
              :key="item.command"
              type="button"
              class="mobile-account-link"
              @click="handleCommand(item.command)"
            >
              <span class="mobile-account-icon"><el-icon><component :is="item.icon" /></el-icon></span>
              {{ item.label }}
            </button>
            <button type="button" class="mobile-account-link" @click="handleCommand('logout')">
              <span class="mobile-account-icon"><el-icon><SwitchButton /></el-icon></span>
              退出登录
            </button>
          </div>

          <div class="mobile-menu-actions">
            <router-link v-if="canPublish" class="el-button el-button--primary" to="/publish" @click="menuOpen = false">
              <el-icon><Plus /></el-icon>
              发布教材
            </router-link>
            <template v-if="!isLoggedIn">
              <router-link class="el-button el-button--primary" :to="loginRoute" @click="menuOpen = false">登录</router-link>
              <router-link class="el-button" to="/register" @click="menuOpen = false">注册账号</router-link>
            </template>
          </div>

          <p class="mobile-menu-note">线上预约 · 线下见面 · 不接真实支付</p>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowDown,
  ArrowRight,
  Close,
  Menu,
  Plus,
  Reading,
  Setting,
  Star,
  SwitchButton,
  User,
} from '@element-plus/icons-vue'
import BrandMark from './BrandMark.vue'
import { useAuth } from '@/stores/auth'
import { roleLabel } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const menuOpen = ref(false)

const navLinks = computed(() => {
  const links = [
    { to: '/', label: '找教材' },
    { to: '/insights', label: '数据洞察' },
  ]
  if (!auth.isAuthenticated() || auth.isStudent.value) links.push({ to: '/ai', label: 'AI 估价' })
  if (auth.isStudent.value) links.push({ to: '/orders', label: '我的订单' })
  if (auth.isAdminOrAuditor.value) links.push({ to: '/admin', label: '验收中心' })
  return links
})

const userMenu = computed(() => {
  const items = [{ command: 'profile', label: '个人资料', icon: User }]
  if (auth.isStudent.value) {
    items.push(
      { command: 'favorites', label: '我的收藏', icon: Star },
      { command: 'my-listings', label: '我的挂牌', icon: Reading },
    )
  }
  if (auth.isAdminOrAuditor.value) {
    items.push({ command: 'admin', label: '验收中心', icon: Setting, divided: true })
  }
  items.push({ command: 'logout', label: '退出登录', icon: SwitchButton, divided: true })
  return items
})

const mobileAccountLinks = computed(() =>
  userMenu.value.filter((item) => !['admin', 'logout'].includes(item.command)),
)

const isLoggedIn = computed(() => auth.isAuthenticated())
const canPublish = computed(() => !auth.isAuthenticated() || auth.isStudent.value)
const userName = computed(() => auth.state.user?.nickname || '我的账户')
const userInitial = computed(() => Array.from(userName.value)[0] || '书')
const roleText = computed(() => roleLabel(auth.state.user?.roles || []))
const loginRoute = computed(() =>
  route.path === '/login'
    ? { name: 'login' }
    : { name: 'login', query: { redirect: route.fullPath } },
)

function isActive(link) {
  if (link.to === '/') return route.path === '/'
  return route.path === link.to || route.path.startsWith(`${link.to}/`)
}

function closeMenu() {
  menuOpen.value = false
}

async function handleCommand(command) {
  menuOpen.value = false
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('退出后需要重新登录，确定要退出吗？', '退出登录', {
        confirmButtonText: '退出登录',
        cancelButtonText: '留在书循环',
        type: 'warning',
      })
    } catch {
      return
    }
    await auth.logout().catch(() => {})
    ElMessage.success('已退出登录')
    await router.push({ name: 'home' })
    return
  }
  const names = {
    profile: 'profile',
    favorites: 'favorites',
    'my-listings': 'my-listings',
    admin: 'admin',
  }
  if (names[command]) await router.push({ name: names[command] })
}

function onKeydown(event) {
  if (event.key === 'Escape' && menuOpen.value) menuOpen.value = false
}

watch(menuOpen, (open) => {
  document.documentElement.style.overflow = open ? 'hidden' : ''
})

watch(
  () => route.fullPath,
  () => closeMenu(),
)

window.addEventListener('keydown', onKeydown)
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.documentElement.style.overflow = ''
})
</script>

<style scoped>
.site-header {
  position: sticky;
  top: 0;
  z-index: 60;
  background: rgba(245, 240, 230, 0.88);
  border-bottom: 1px solid rgba(31, 42, 36, 0.07);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
}
.header-inner {
  display: flex;
  align-items: center;
  gap: 34px;
  height: 76px;
}
.brand {
  display: inline-flex;
  flex: none;
  align-items: center;
  gap: 11px;
  color: var(--bc-ink);
}
.brand-copy {
  display: flex;
  flex-direction: column;
  line-height: 1.1;
}
.brand-copy strong {
  font-family: var(--bc-font-heading);
  font-size: 21px;
  letter-spacing: 0.08em;
}
.brand-copy small {
  margin-top: 5px;
  color: var(--bc-muted-light);
  font-family: 'Segoe UI', sans-serif;
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.15em;
  text-transform: uppercase;
}
.desktop-nav {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 8px;
}
.nav-link {
  position: relative;
  padding: 8px 13px;
  color: #56625c;
  font-size: 14px;
  font-weight: 600;
  border-radius: 999px;
  transition: color 0.2s ease, background 0.2s ease;
}
.nav-link::after {
  content: '';
  position: absolute;
  left: 50%;
  bottom: 2px;
  width: 4px;
  height: 4px;
  background: transparent;
  border-radius: 50%;
  transform: translateX(-50%);
  transition: background 0.2s ease;
}
.nav-link:hover {
  color: var(--bc-primary);
  background: rgba(255, 253, 248, 0.62);
}
.nav-link.is-active {
  color: var(--bc-primary);
}
.nav-link.is-active::after {
  background: var(--bc-accent);
}
.header-actions {
  display: flex;
  flex: none;
  align-items: center;
  gap: 12px;
}
.publish-cta {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  color: #fffbf1;
  font-size: 13px;
  font-weight: 700;
  background: var(--bc-primary);
  border-radius: 999px;
  box-shadow: 0 8px 18px rgba(31, 111, 92, 0.2);
  transition: transform 0.2s ease, background 0.2s ease;
}
.publish-cta:hover {
  background: var(--bc-primary-deep);
  transform: translateY(-1px);
}
.login-link {
  padding: 8px 11px;
  color: var(--bc-ink-soft);
  font-size: 14px;
  font-weight: 600;
}
.login-link:hover {
  color: var(--bc-primary);
}
.register-link {
  padding: 9px 16px;
  color: var(--bc-primary);
  font-size: 13px;
  font-weight: 700;
  background: var(--bc-surface);
  border: 1px solid rgba(31, 111, 92, 0.22);
  border-radius: 999px;
  transition: background 0.2s ease, box-shadow 0.2s ease;
}
.register-link:hover {
  background: #fff;
  box-shadow: var(--bc-shadow-sm);
}
.user-chip {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 5px 8px 5px 6px;
  color: var(--bc-ink);
  font: inherit;
  background: rgba(255, 253, 248, 0.74);
  border: 1px solid var(--bc-border);
  border-radius: 999px;
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
}
.user-chip:hover {
  background: var(--bc-surface);
  border-color: rgba(31, 111, 92, 0.26);
}
.user-avatar {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 32px;
  height: 32px;
  color: #fff9ed;
  font-family: var(--bc-font-heading);
  font-size: 16px;
  font-weight: 700;
  background: linear-gradient(145deg, #3c8c76, #1c594a);
  border-radius: 50%;
}
.user-avatar--large {
  width: 44px;
  height: 44px;
  font-size: 20px;
}
.user-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  max-width: 96px;
  line-height: 1.25;
}
.user-meta strong {
  max-width: 100%;
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-meta small {
  color: var(--bc-muted);
  font-size: 10px;
}
.user-arrow {
  color: var(--bc-muted);
  font-size: 11px;
}
.menu-button {
  display: none;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  color: var(--bc-ink);
  background: rgba(255, 253, 248, 0.6);
  border: 1px solid var(--bc-border);
  border-radius: 50%;
  cursor: pointer;
}
.mobile-menu-layer {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: flex;
  justify-content: flex-end;
  background: rgba(15, 27, 22, 0.42);
  backdrop-filter: blur(4px);
}
.mobile-menu-panel {
  display: flex;
  flex-direction: column;
  width: min(360px, 88vw);
  height: 100%;
  padding: 22px 22px 28px;
  overflow: auto;
  background: #fbf7ef;
  box-shadow: -18px 0 60px rgba(20, 31, 26, 0.18);
}
.mobile-menu-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28px;
}
.mobile-close {
  display: inline-grid;
  place-items: center;
  width: 38px;
  height: 38px;
  color: var(--bc-ink);
  background: transparent;
  border: 1px solid var(--bc-border);
  border-radius: 50%;
  cursor: pointer;
}
.mobile-user-card,
.mobile-guest-card {
  padding: 16px;
  margin-bottom: 24px;
  background: var(--bc-surface);
  border: 1px solid var(--bc-border);
  border-radius: 16px;
}
.mobile-user-card {
  display: flex;
  align-items: center;
  gap: 12px;
}
.mobile-user-card strong,
.mobile-user-card span {
  display: block;
}
.mobile-user-card strong {
  font-size: 15px;
}
.mobile-user-card div span {
  margin-top: 4px;
  color: var(--bc-muted);
  font-size: 12px;
}
.mobile-guest-card strong {
  font-size: 14px;
}
.mobile-guest-card p {
  margin: 6px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
}
.mobile-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.mobile-nav-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 4px;
  color: var(--bc-ink-soft);
  font-size: 16px;
  font-weight: 600;
  border-bottom: 1px solid rgba(31, 42, 36, 0.07);
}
.mobile-nav-link .el-icon {
  color: var(--bc-muted-light);
}
.mobile-nav-link.is-active {
  color: var(--bc-primary);
}
.mobile-account-group {
  margin-top: 26px;
}
.mobile-group-label {
  margin-bottom: 8px;
  color: var(--bc-muted-light);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
}
.mobile-account-link {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 0;
  color: var(--bc-ink-soft);
  font: inherit;
  text-align: left;
  background: transparent;
  border: 0;
  cursor: pointer;
}
.mobile-account-icon {
  display: inline-grid;
  place-items: center;
  width: 28px;
  height: 28px;
  color: var(--bc-primary);
  background: var(--bc-primary-soft);
  border-radius: 9px;
}
.mobile-menu-actions {
  display: flex;
  gap: 10px;
  margin-top: auto;
  padding-top: 26px;
}
.mobile-menu-actions .el-button {
  flex: 1;
}
.mobile-menu-note {
  margin: 18px 0 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  text-align: center;
}
.mobile-menu-enter-active,
.mobile-menu-leave-active {
  transition: opacity 0.2s ease;
}
.mobile-menu-enter-active .mobile-menu-panel,
.mobile-menu-leave-active .mobile-menu-panel {
  transition: transform 0.26s ease;
}
.mobile-menu-enter-from,
.mobile-menu-leave-to {
  opacity: 0;
}
.mobile-menu-enter-from .mobile-menu-panel,
.mobile-menu-leave-to .mobile-menu-panel {
  transform: translateX(100%);
}
@media (max-width: 960px) {
  .desktop-nav {
    display: none;
  }
  .header-inner {
    justify-content: space-between;
    height: 68px;
  }
  .menu-button {
    display: inline-flex;
  }
  .publish-cta {
    display: none;
  }
}
@media (max-width: 560px) {
  .header-inner {
    gap: 12px;
  }
  .brand-copy small {
    display: none;
  }
  .brand-copy strong {
    font-size: 19px;
  }
  .brand-mark {
    width: 34px !important;
    height: 34px !important;
  }
  .user-meta,
  .user-arrow {
    display: none;
  }
  .user-chip {
    padding: 4px;
  }
  .login-link {
    padding-inline: 6px;
  }
  .register-link {
    padding-inline: 12px;
  }
}
</style>
