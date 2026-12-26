<template>
  <AuthShell
    eyebrow="JOIN THE CIRCLE"
    title="创建你的书循环账号"
    subtitle="用一个学号，加入校园教材的下一段旅程。"
  >
    <el-form
      ref="formRef"
      class="auth-form"
      :model="form"
      :rules="rules"
      label-position="top"
      @submit.prevent="submit"
    >
      <div class="form-grid">
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="form.nickname" size="large" maxlength="50" placeholder="例如：小书" autocomplete="nickname" />
        </el-form-item>
        <el-form-item label="学号" prop="student_no">
          <el-input
            v-model="form.student_no"
            size="large"
            maxlength="20"
            placeholder="4—20 位数字"
            autocomplete="username"
          />
        </el-form-item>
      </div>
      <div class="form-grid">
        <el-form-item label="校区" prop="campus">
          <el-input v-model="form.campus" size="large" maxlength="50" placeholder="例如：东校区" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input
            v-model="form.phone"
            size="large"
            maxlength="11"
            placeholder="11 位手机号"
            autocomplete="tel"
          />
        </el-form-item>
      </div>
      <div class="form-grid">
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            size="large"
            type="password"
            show-password
            placeholder="8—128 位"
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input
            v-model="form.confirm"
            size="large"
            type="password"
            show-password
            placeholder="再次输入密码"
            autocomplete="new-password"
          />
        </el-form-item>
      </div>

      <div class="privacy-note">
        <el-icon><Lock /></el-icon>
        <span>密码只以不可逆哈希保存；手机号只保存密文、查重指纹和尾号，页面只显示脱敏结果。</span>
      </div>

      <el-button class="auth-submit" type="primary" size="large" native-type="submit" :loading="submitting">
        {{ submitting ? '正在创建…' : '创建账号' }}
      </el-button>
    </el-form>

    <p class="auth-switch">
      已经有账号？
      <router-link :to="{ name: 'login', query: redirectQuery }">直接登录</router-link>
    </p>
  </AuthShell>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock } from '@element-plus/icons-vue'
import AuthShell from '@/layouts/AuthShell.vue'
import { useAuth } from '@/stores/auth'
import { getErrorMessage } from '@/api/http'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const formRef = ref(null)
const submitting = ref(false)
const form = reactive({
  nickname: '',
  student_no: '',
  campus: '',
  phone: '',
  password: '',
  confirm: '',
})

const validateConfirm = (_rule, value, callback) => {
  if (!value) callback(new Error('请再次输入密码'))
  else if (value !== form.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}

const rules = {
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 50, message: '昵称最多 50 个字', trigger: 'blur' },
  ],
  student_no: [
    { required: true, message: '请输入学号', trigger: 'blur' },
    { pattern: /^[0-9]{4,20}$/, message: '学号应为 4—20 位数字', trigger: 'blur' },
  ],
  campus: [
    { required: true, message: '请输入校区', trigger: 'blur' },
    { min: 1, max: 50, message: '校区最多 50 个字', trigger: 'blur' },
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9][0-9]{9}$/, message: '请输入正确的 11 位手机号', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, max: 128, message: '密码长度为 8—128 位', trigger: 'blur' },
  ],
  confirm: [{ validator: validateConfirm, trigger: 'blur' }],
}

const redirectQuery = computed(() =>
  typeof route.query.redirect === 'string' ? { redirect: route.query.redirect } : {},
)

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
    await auth.register({
      nickname: form.nickname.trim(),
      student_no: form.student_no.trim(),
      campus: form.campus.trim(),
      phone: form.phone.trim(),
      password: form.password,
    })
    ElMessage.success('账号创建成功，已自动登录')
    await router.replace(safeRedirect())
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '创建账号失败，请稍后重试'))
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.auth-form {
  margin-top: 4px;
}
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 14px;
}
.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}
.privacy-note {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px 13px;
  margin: 2px 0 18px;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.65;
  background: rgba(255, 253, 248, 0.68);
  border: 1px solid rgba(31, 111, 92, 0.15);
  border-radius: 11px;
}
.privacy-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-primary);
}
.auth-submit {
  width: 100%;
  letter-spacing: 0.08em;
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
@media (max-width: 520px) {
  .form-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
}
</style>
