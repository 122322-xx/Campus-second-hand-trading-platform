import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '@/layouts/AppLayout.vue'
import { bootstrap, hasAnyRole, hasRole, isAuthenticated } from '@/stores/auth'

const routes = [
  {
    path: '/',
    component: AppLayout,
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/HomeView.vue'),
        meta: { title: '找教材' },
      },
      {
        path: 'insights',
        name: 'insights',
        component: () => import('@/views/InsightsView.vue'),
        meta: { title: '数据洞察' },
      },
      {
        path: 'listings/:id(\\d+)',
        name: 'listing-detail',
        component: () => import('@/views/ListingDetailView.vue'),
        props: true,
        meta: { title: '教材详情' },
      },
      {
        path: 'publish',
        name: 'publish',
        component: () => import('@/views/PublishView.vue'),
        meta: { title: '发布教材', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'my-listings',
        name: 'my-listings',
        component: () => import('@/views/MyListingsView.vue'),
        meta: { title: '我的挂牌', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'favorites',
        name: 'favorites',
        component: () => import('@/views/FavoritesView.vue'),
        meta: { title: '我的收藏', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'orders',
        name: 'orders',
        component: () => import('@/views/OrdersView.vue'),
        meta: { title: '我的订单', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'orders/:id(\\d+)',
        name: 'order-detail',
        component: () => import('@/views/OrderDetailView.vue'),
        props: true,
        meta: { title: '订单详情', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'ai',
        name: 'ai-pricing',
        component: () => import('@/views/AiPricingView.vue'),
        meta: { title: 'AI 估价', requiresAuth: true, roles: ['STUDENT'] },
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('@/views/AdminView.vue'),
        meta: { title: '验收中心', requiresAuth: true, roles: ['ADMIN', 'AUDITOR'] },
      },
      {
        path: 'profile',
        name: 'profile',
        component: () => import('@/views/ProfileView.vue'),
        meta: { title: '个人资料', requiresAuth: true },
      },
      {
        path: ':pathMatch(.*)*',
        name: 'not-found',
        component: () => import('@/views/NotFoundView.vue'),
        meta: { title: '页面未找到' },
      },
    ],
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录', guestOnly: true },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { title: '注册', guestOnly: true },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.path === from.path) return false
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  await bootstrap()

  if (to.meta.requiresAuth && !isAuthenticated()) {
    return {
      name: 'login',
      query: { redirect: to.fullPath },
    }
  }

  if (to.meta.roles?.length && !hasAnyRole(to.meta.roles)) {
    return { name: 'home', query: { forbidden: to.path } }
  }

  // The seed auditor also has STUDENT, but backend Student endpoints reject any
  // AUDITOR. Keep student-only routes and their API access aligned.
  if (to.meta.roles?.includes('STUDENT') && hasRole('AUDITOR')) {
    return { name: 'home', query: { forbidden: to.path } }
  }

  if (to.meta.guestOnly && isAuthenticated()) {
    return { name: 'home' }
  }

  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 书循环` : '书循环'
})

export default router
