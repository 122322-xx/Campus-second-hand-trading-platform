<template>
  <AuthShell
    eyebrow="WELCOME BACK"
    title="欢迎回到书循环"
    subtitle="登录后，继续发布、预约或管理你的校园教材。"
  >
    <div v-if="expired" class="form-notice">
      <el-icon><Clock /></el-icon>
      登录已过期，请重新登录。
    </div>

    <el-form
      ref="formRef"
      class="auth-form"
      :model="form"
      :rules="rules"
      label-position="top"
      @submit.prevent="submit"
    >
      <el-form-item label="学号" prop="student_no">
        <el-input
          v-model="form.student_no"
          size="large"
          maxlength="20"
          autocomplete="username"
          placeholder="请输入学号"
          :prefix-icon="User"
        />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input
          v-model="form.password"
          size="large"
          type="password"
          show-password
          autocomplete="current-password"
          placeholder="请输入密码"
          :prefix-icon="Lock"
          @keyup.enter="submit"
        />
      </el-form-item>
      <el-button class="auth-submit" type="primary" size="large" native-type="submit" :loading="submitting">
        {{ submitting ? '正在登录…' : '登录' }}
      </el-button>
    </el-form>

    <p class="auth-switch">
      还没有账号？
      <router-link :to="{ name: 'register', query: redirectQuery }">创建一个</router-link>
    </p>

    <div class="demo-box">
      <div class="demo-box-head">
        <strong>合成演示账号</strong>
        <span>仅用于课程演示</span>
      </div>
      <div class="demo-accounts">
        <button type="button" @click="fillAccount('2026000004')">卖家 0004</button>
        <button type="button" @click="fillAccount('2026000005')">买家 0005</button>
        <button type="button" @click="fillAccount('2026000001')">管理员 0001</button>
        <button type="button" @click="fillAccount('2026000003')">审计员 0003</button>
      </div>
      <p class="demo-password">
        统一演示密码：<code>{{ DEMO_PASSWORD }}</code>
        <span> · 仅适用于合成数据</span>
      </p>
    </div>
  </AuthShell>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Clock, Lock, User } from '@element-plus/icons-vue'
import AuthShell from '@/layouts/AuthShell.vue'
import { useAuth } from '@/stores/auth'
import { getErrorMessage } from '@/api/http'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const formRef = ref(null)
const submitting = ref(false)
const form = reactive({
  student_no: '',
  password: '',
})

const rules = {
  student_no: [
    { required: true, message: '请输入学号', trigger: 'blur' },
    { pattern: /^[0-9]{4,20}$/, message: '学号应为 4—20 位数字', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, max: 128, message: '密码长度为 8—128 位', trigger: 'blur' },
  ],
}

const expired = computed(() => route.query.expired === '1')
const redirectQuery = computed(() =>
  typeof route.query.redirect === 'string' ? { redirect: route.query.redirect } : {},
)

const DEMO_PASSWORD = 'BookCycle@2026'

function fillAccount(studentNo) {
  form.student_no = studentNo
  form.password = DEMO_PASSWORD
}

function safeRedirect() {
  const redirect = route.query.redirect
  if (typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')) {
    return redirect
  }
  return { name: 'home' }
}

async function submit() {
  if (submitting.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  submitting.value = true
  try {
    await auth.login({
      student_no: form.student_no.trim(),
      password: form.password,
    })
    ElMessage.success('登录成功')
    await router.replace(safeRedirect())
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '登录失败，请稍后重试'))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.auth-form {
  margin-top: 4px;
}
.auth-form :deep(.el-form-item) {
  margin-bottom: 18px;
}
.auth-submit {
  width: 100%;
  margin-top: 6px;
  letter-spacing: 0.08em;
}
.form-notice {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 11px 13px;
  margin-bottom: 20px;
  color: #926212;
  font-size: 13px;
  background: #fbf2df;
  border: 1px solid #f0dbaf;
  border-radius: 10px;
}
.auth-switch {
  margin: 21px 0 0;
  color: var(--bc-muted);
  font-size: 13px;
  text-align: center;
}
.auth-switch a {
  color: var(--bc-primary);
  font-weight: 700;
}
.demo-box {
  margin-top: 34px;
  padding: 16px 16px 14px;
  background: rgba(255, 253, 248, 0.65);
  border: 1px dashed rgba(31, 111, 92, 0.22);
  border-radius: 14px;
}
.demo-box-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}
.demo-box-head strong {
  color: var(--bc-ink-soft);
  font-size: 12px;
}
.demo-box-head span {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.demo-accounts {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
  margin-top: 11px;
}
.demo-accounts button {
  padding: 5px 9px;
  color: var(--bc-primary-deep);
  font: inherit;
  font-size: 11px;
  background: var(--bc-primary-soft);
  border: 1px solid rgba(31, 111, 92, 0.13);
  border-radius: 7px;
  cursor: pointer;
  transition: background 0.2s ease;
}
.demo-accounts button:hover {
  background: #d8ebe3;
}
.demo-password {
  margin: 11px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.7;
}
.demo-password code {
  padding: 2px 5px;
  color: var(--bc-ink-soft);
  font-family: Consolas, monospace;
  background: rgba(31, 42, 36, 0.06);
  border-radius: 4px;
}
.demo-password span {
  color: var(--bc-muted-light);
}
</style>
