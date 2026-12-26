import { createApp } from 'vue'
import ElementPlus, { ElMessage } from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import 'element-plus/dist/index.css'
import '@/styles/theme.css'
import '@/styles/base.css'
import App from './App.vue'
import router from './router'
import { bootstrap, clearSession } from '@/stores/auth'

const app = createApp(App)

for (const [name, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(name, component)
}

app.use(ElementPlus, { locale: zhCn })
app.use(router)

let sessionHandling = false

window.addEventListener('bookcycle:session-expired', async () => {
  if (sessionHandling) return
  sessionHandling = true
  clearSession()
  ElMessage.warning('登录已过期，请重新登录')
  const current = router.currentRoute.value
  try {
    if (current.meta.requiresAuth) {
      await router.replace({
        name: 'login',
        query: { expired: '1', redirect: current.fullPath },
      })
    }
  } finally {
    window.setTimeout(() => {
      sessionHandling = false
    }, 300)
  }
})

async function start() {
  try {
    await bootstrap()
  } catch {
    // The app can still show public pages; protected calls surface their own errors.
  }
  try {
    await router.isReady()
  } catch {
    // Navigation errors are handled by the router guard and individual views.
  }
  app.mount('#app')
}

start()
