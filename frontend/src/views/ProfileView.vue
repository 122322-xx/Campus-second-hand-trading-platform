<template>
  <div class="profile-page">
    <div class="container">
      <PageHeader
        eyebrow="MY ACCOUNT"
        title="个人资料"
        description="管理你的展示昵称、校区和手机号。页面只显示脱敏手机号，完整号码不会从这里返回。"
      >
        <template #actions>
          <el-button v-if="isStudent" native-type="button" @click="logout">退出登录</el-button>
        </template>
      </PageHeader>

      <div class="profile-grid">
        <section class="profile-card">
          <div class="profile-texture" aria-hidden="true"></div>
          <div class="profile-avatar">{{ initial }}</div>
          <p class="profile-kicker">CAMPUS READER</p>
          <h2>{{ user?.nickname || '书循环同学' }}</h2>
          <p class="profile-campus">
            <el-icon><Location /></el-icon>
            {{ user?.campus || '校区未填写' }}
          </p>
          <div class="profile-roles">
            <span v-for="role in user?.roles || []" :key="role" class="role-pill">{{ ROLE_LABELS[role] || role }}</span>
          </div>
          <dl class="profile-facts">
            <div>
              <dt>手机号</dt>
              <dd>{{ user?.phone_masked || '—' }}</dd>
            </div>
            <div>
              <dt>账户状态</dt>
              <dd><span class="status-dot"></span>正常（已激活）</dd>
            </div>
            <div>
              <dt>用户编号</dt>
              <dd>#{{ user?.user_id }}</dd>
            </div>
          </dl>
          <div class="profile-quote">
            <el-icon><Reading /></el-icon>
            <p>每一本读完的书，都有下一段旅程。</p>
          </div>
        </section>

        <section class="panel profile-form-panel">
          <div class="form-heading">
            <div>
              <p class="eyebrow">PROFILE SETTINGS</p>
              <h2>编辑资料</h2>
            </div>
            <el-tag v-if="!isStudent" effect="plain" type="info">当前角色只读</el-tag>
          </div>

          <el-alert
            v-if="!isStudent"
            class="readonly-alert"
            type="info"
            :closable="false"
            show-icon
            title="管理员和审计员账号不能在这里修改学生资料；需要修改时请使用相应角色账号。"
          />

          <el-form ref="formRef" :model="form" :rules="rules" label-position="top" @submit.prevent="submit">
            <el-form-item label="昵称" prop="nickname">
              <el-input v-model="form.nickname" maxlength="50" size="large" :disabled="!isStudent" placeholder="展示给其他同学的名字" />
            </el-form-item>
            <el-form-item label="校区" prop="campus">
              <el-input v-model="form.campus" maxlength="50" size="large" :disabled="!isStudent" placeholder="例如：东校区" />
            </el-form-item>
            <el-form-item label="手机号" prop="phone">
              <el-input
                v-model="form.phone"
                maxlength="11"
                size="large"
                :disabled="!isStudent"
                placeholder="留空则保持当前手机号"
                autocomplete="tel"
              />
              <p class="phone-hint">当前显示：{{ user?.phone_masked || '—' }}。修改后会重新加密并更新查重指纹。</p>
            </el-form-item>
            <div v-if="errorMessage" class="form-error" role="alert">{{ errorMessage }}</div>
            <div class="form-actions">
              <el-button type="primary" size="large" native-type="submit" :loading="submitting" :disabled="!isStudent">
                保存资料
              </el-button>
              <span class="form-hint">密码和完整手机号不会出现在页面、日志或公开接口里。</span>
            </div>
          </el-form>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Location, Reading } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { useAuth } from '@/stores/auth'
import { getErrorMessage } from '@/api/http'
import { ROLE_LABELS } from '@/utils/format'

const router = useRouter()
const auth = useAuth()

const formRef = ref(null)
const submitting = ref(false)
const errorMessage = ref('')
const form = reactive({
  nickname: '',
  campus: '',
  phone: '',
})

const user = computed(() => auth.state.user)
const isStudent = computed(() => auth.isStudent.value)
const initial = computed(() => Array.from(user.value?.nickname || '书')[0] || '书')

const validatePhone = (_rule, value, callback) => {
  if (!value) callback()
  else if (!/^1[3-9][0-9]{9}$/.test(value)) callback(new Error('请输入正确的 11 位手机号'))
  else callback()
}

const rules = {
  nickname: [
    { required: true, message: '请输入昵称', trigger: 'blur' },
    { min: 1, max: 50, message: '昵称最多 50 个字', trigger: 'blur' },
  ],
  campus: [
    { required: true, message: '请输入校区', trigger: 'blur' },
    { min: 1, max: 50, message: '校区最多 50 个字', trigger: 'blur' },
  ],
  phone: [{ validator: validatePhone, trigger: 'blur' }],
}

function resetForm() {
  form.nickname = user.value?.nickname || ''
  form.campus = user.value?.campus || ''
  form.phone = ''
  errorMessage.value = ''
}

resetForm()

watch(
  () => user.value?.user_id,
  () => resetForm(),
)

async function submit() {
  if (submitting.value || !isStudent.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  submitting.value = true
  errorMessage.value = ''
  try {
    const payload = {
      nickname: form.nickname.trim(),
      campus: form.campus.trim(),
    }
    if (form.phone.trim()) payload.phone = form.phone.trim()
    await auth.updateProfile(payload)
    ElMessage.success('资料已保存')
    form.phone = ''
  } catch (error) {
    errorMessage.value = getErrorMessage(error, '资料保存失败，请稍后重试')
    ElMessage.error(errorMessage.value)
  } finally {
    submitting.value = false
  }
}

async function logout() {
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
}
</script>

<style scoped>
.profile-page {
  padding: 44px 0 78px;
}
.profile-grid {
  display: grid;
  grid-template-columns: minmax(250px, 0.72fr) minmax(0, 1.28fr);
  align-items: start;
  gap: 24px;
}
.profile-card {
  position: relative;
  padding: 34px 28px 25px;
  overflow: hidden;
  color: #fff8ec;
  background:
    radial-gradient(260px 180px at 100% 0%, rgba(214, 154, 78, 0.22), transparent 70%),
    linear-gradient(145deg, #1d5a4b, #153f35);
  border-radius: var(--bc-radius-md);
  box-shadow: 0 20px 48px rgba(20, 59, 49, 0.19);
}
.profile-texture {
  position: absolute;
  top: -80px;
  right: -90px;
  width: 260px;
  height: 260px;
  border: 1px solid rgba(255, 248, 236, 0.15);
  border-radius: 50%;
}
.profile-texture::after {
  content: '';
  position: absolute;
  inset: 42px;
  border: 1px solid rgba(214, 154, 78, 0.24);
  border-radius: 50%;
}
.profile-avatar {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 64px;
  height: 64px;
  color: var(--bc-primary-deep);
  font-family: var(--bc-font-heading);
  font-size: 31px;
  background: #e4c18a;
  border-radius: 22px 22px 22px 8px;
}
.profile-kicker {
  position: relative;
  z-index: 1;
  margin: 23px 0 0;
  color: rgba(255, 248, 236, 0.5);
  font-family: 'Segoe UI', sans-serif;
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.18em;
}
.profile-card h2 {
  position: relative;
  z-index: 1;
  margin: 7px 0 0;
  font-size: 28px;
  color: #fff8ec;
}
.profile-campus {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 8px 0 0;
  color: rgba(255, 248, 236, 0.64);
  font-size: 12px;
}
.profile-roles {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 18px;
}
.role-pill {
  padding: 4px 8px;
  color: #e5bf87;
  font-size: 10px;
  font-weight: 700;
  background: rgba(255, 248, 236, 0.09);
  border: 1px solid rgba(229, 191, 135, 0.23);
  border-radius: 999px;
}
.profile-facts {
  position: relative;
  z-index: 1;
  margin: 29px 0 0;
  padding-top: 20px;
  border-top: 1px solid rgba(255, 248, 236, 0.14);
}
.profile-facts div {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}
.profile-facts dt {
  color: rgba(255, 248, 236, 0.5);
  font-size: 11px;
}
.profile-facts dd {
  margin: 0;
  color: rgba(255, 248, 236, 0.86);
  font-size: 11px;
}
.status-dot {
  display: inline-block;
  width: 5px;
  height: 5px;
  margin-right: 5px;
  background: #78c592;
  border-radius: 50%;
  vertical-align: 2px;
}
.profile-quote {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding-top: 19px;
  border-top: 1px solid rgba(255, 248, 236, 0.14);
}
.profile-quote .el-icon {
  flex: none;
  margin-top: 2px;
  color: #ddb46e;
}
.profile-quote p {
  margin: 0;
  color: rgba(255, 248, 236, 0.55);
  font-family: var(--bc-font-heading);
  font-size: 13px;
  line-height: 1.7;
}
.profile-form-panel {
  padding: 28px 30px 24px;
}
.form-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 25px;
}
.form-heading .eyebrow {
  margin-bottom: 5px;
}
.form-heading h2 {
  margin: 0;
  font-size: 24px;
}
.readonly-alert {
  margin-bottom: 20px;
}
.profile-form-panel :deep(.el-form-item) {
  margin-bottom: 18px;
}
.phone-hint {
  margin: 5px 0 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  line-height: 1.6;
}
.form-error {
  padding: 10px 12px;
  margin-bottom: 14px;
  color: var(--bc-danger);
  font-size: 12px;
  background: #faecea;
  border-radius: 9px;
}
.form-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 14px;
  padding-top: 5px;
}
.form-hint {
  color: var(--bc-muted-light);
  font-size: 11px;
}
@media (max-width: 800px) {
  .profile-grid {
    grid-template-columns: 1fr;
  }
  .profile-card {
    max-width: 520px;
  }
}
@media (max-width: 560px) {
  .profile-page {
    padding-top: 30px;
  }
  .profile-form-panel {
    padding: 21px 19px;
  }
}
</style>
