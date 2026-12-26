<template>
  <div class="import-tab">
    <section class="panel import-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">S2 · CSV SEED & APPEND</p>
          <h2>管理员 CSV 导入</h2>
        </div>
        <span class="source-pill"><el-icon><UploadFilled /></el-icon>BOUNDED IMPORT</span>
      </div>
      <p class="panel-desc">
        上传 UTF-8 的分类、课程或书目 CSV，单文件最多 2 MiB、2000 行。已有主键内容一致时会跳过；内容冲突、重复业务键或无效外键会整批失败并回滚。
      </p>

      <el-alert
        v-if="!canWrite"
        type="info"
        :closable="false"
        show-icon
        title="审计员只读：CSV 导入需要管理员账号，当前页面不会提交任何数据。"
      />

      <template v-else>
        <div class="resource-switch" role="radiogroup" aria-label="导入资源">
          <button
            v-for="item in RESOURCES"
            :key="item.value"
            type="button"
            class="resource-button"
            :class="{ 'is-active': resource === item.value }"
            role="radio"
            :aria-checked="resource === item.value"
            @click="changeResource(item.value)"
          >
            <span class="resource-icon"><el-icon><component :is="item.icon" /></el-icon></span>
            <span>
              <strong>{{ item.label }}</strong>
              <small>{{ item.table }}</small>
            </span>
          </button>
        </div>

        <div class="import-content">
          <div class="format-card">
            <div class="format-head">
              <div>
                <p class="eyebrow">EXPECTED HEADER</p>
                <h3>{{ activeMeta.label }}表头</h3>
              </div>
              <el-button text type="primary" size="small" :icon="Download" @click="downloadTemplate">下载表头模板</el-button>
            </div>
            <code class="header-code">{{ activeMeta.headers }}</code>
            <p class="header-note">
              首列可以额外加 <code>{{ activeMeta.pk }}</code>（正整数）。同主键内容一致时跳过；主键已存在但内容不一致会报错，不会覆盖。
            </p>
            <ul class="format-hints">
              <li v-for="hint in activeMeta.hints" :key="hint">{{ hint }}</li>
            </ul>
          </div>

          <div class="upload-box">
            <label class="csv-drop" for="admin-csv-upload" :class="{ 'has-file': selectedFile }">
              <el-icon class="drop-icon"><UploadFilled /></el-icon>
              <strong>{{ selectedFile ? selectedFile.name : '选择一个 CSV 文件' }}</strong>
              <span v-if="selectedFile">{{ formatBytes(selectedFile.size) }} · 点击更换文件</span>
              <span v-else>UTF-8（支持 BOM）· 最大 2 MiB · 最多 2000 行</span>
              <input
                id="admin-csv-upload"
                ref="fileInput"
                type="file"
                accept=".csv,text/csv"
                class="file-input"
                @change="onFileChange"
              />
            </label>
            <p v-if="fileError" class="file-error" role="alert">{{ fileError }}</p>
            <div class="upload-actions">
              <el-button
                type="primary"
                native-type="button"
                :loading="importing"
                :disabled="!selectedFile || importing"
                @click="submit"
              >
                {{ importing ? '正在导入…' : '开始导入' }}
              </el-button>
              <el-button v-if="selectedFile" text native-type="button" :disabled="importing" @click="clearFile">清除文件</el-button>
            </div>
          </div>
        </div>

        <div v-if="importResult" class="import-result" role="status">
          <span class="result-check"><el-icon><CircleCheck /></el-icon></span>
          <div>
            <h3>{{ resultLabel }}导入完成</h3>
            <p>
              新增 <strong>{{ importResult.inserted }}</strong> 条，跳过 <strong>{{ importResult.skipped }}</strong> 条。
              <span>审计记录 #{{ importResult.audit_id }} 已写入。</span>
            </p>
          </div>
          <el-button text native-type="button" @click="importResult = null">关闭</el-button>
        </div>
      </template>

      <div class="import-pretty-note">
        <el-icon><InfoFilled /></el-icon>
        <p>
          导入只追加或跳过，不会替换已有记录。失败时整批回滚，CSV 行号会随错误信息返回；这是为了保证种子数据可重复、可核对。
        </p>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  CircleCheck,
  Collection,
  Download,
  InfoFilled,
  Notebook,
  Reading,
  UploadFilled,
} from '@element-plus/icons-vue'
import { adminApi } from '@/api'
import { getErrorMessage } from '@/api/http'

const props = defineProps({
  canWrite: { type: Boolean, default: false },
})

const emit = defineEmits(['refresh'])

const RESOURCES = [
  {
    value: 'categories',
    label: '分类',
    table: 'category',
    pk: 'category_id',
    headers: 'category_name,description,sort_order',
    icon: Collection,
    hints: [
      'category_name 必填，最长 50 个字符。',
      'description 可为空；sort_order 为整数，默认 0。',
      'category_id 放在首列时可幂等导入，例如：category_id,category_name,description,sort_order。',
    ],
  },
  {
    value: 'courses',
    label: '课程',
    table: 'course',
    pk: 'course_id',
    headers: 'course_code,course_name',
    icon: Notebook,
    hints: [
      'course_code 仅允许字母、数字、下划线和连字符，长度 1—20。',
      'course_name 必填；可加首列 course_id 做幂等关联。',
    ],
  },
  {
    value: 'books',
    label: '书目',
    table: 'book',
    pk: 'book_id',
    headers: 'isbn,title,author,category_id,course_id',
    icon: Reading,
    hints: [
      'isbn 必须是 13 位数字；title 和 author 必填。',
      'category_id 与 course_id 必须是已存在的分类和课程，否则整批失败。',
      '可加首列 book_id；同主键且内容一致会跳过，内容不一致会报错。',
    ],
  },
]

const resource = ref('books')
const selectedFile = ref(null)
const fileInput = ref(null)
const fileError = ref('')
const importing = ref(false)
const importResult = ref(null)

const activeMeta = computed(() => RESOURCES.find((item) => item.value === resource.value) || RESOURCES[0])
const resultLabel = computed(() => {
  if (!importResult.value) return ''
  return RESOURCES.find((item) => item.value === importResult.value.resource)?.label || importResult.value.resource
})

function formatBytes(size) {
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KiB`
  return `${(size / 1024 / 1024).toFixed(2)} MiB`
}

function changeResource(value) {
  if (importing.value) return
  resource.value = value
  fileError.value = ''
  importResult.value = null
}

function onFileChange(event) {
  const file = event.target.files?.[0]
  fileError.value = ''
  importResult.value = null
  if (!file) {
    selectedFile.value = null
    return
  }
  if (!/\.csv$/i.test(file.name) && file.type !== 'text/csv') {
    fileError.value = '请选择扩展名为 .csv 的文件'
    selectedFile.value = null
    event.target.value = ''
    return
  }
  if (file.size > 2 * 1024 * 1024) {
    fileError.value = '文件超过 2 MiB，请拆分后再上传'
    selectedFile.value = null
    event.target.value = ''
    return
  }
  if (file.size === 0) {
    fileError.value = '文件内容为空'
    selectedFile.value = null
    event.target.value = ''
    return
  }
  selectedFile.value = file
}

function clearFile() {
  selectedFile.value = null
  fileError.value = ''
  if (fileInput.value) fileInput.value.value = ''
}

function downloadTemplate() {
  const content = `\uFEFF${activeMeta.value.headers}\r\n`
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `bookcycle-${resource.value}-template.csv`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
  ElMessage.success('表头模板已下载')
}

async function submit() {
  if (!selectedFile.value || importing.value || !props.canWrite) return
  importing.value = true
  fileError.value = ''
  importResult.value = null
  try {
    const result = await adminApi.importCsv(resource.value, selectedFile.value)
    importResult.value = result
    ElMessage.success(`${resultLabel.value}导入完成`)
    emit('refresh')
    clearFile()
  } catch (error) {
    const base = getErrorMessage(error, '导入失败，请检查 CSV 内容')
    fileError.value = error.line ? `${base}（第 ${error.line} 行）` : base
    ElMessage.error(fileError.value)
  } finally {
    importing.value = false
  }
}
</script>

<style scoped>
.import-panel {
  padding: 24px 26px 18px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 9px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 22px;
}
.panel-desc {
  margin: 0 0 20px;
  color: var(--bc-muted);
  font-size: 11.5px;
  line-height: 1.75;
}
.resource-switch {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 11px;
  margin-bottom: 19px;
}
.resource-button {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 13px 14px;
  color: var(--bc-ink-soft);
  font: inherit;
  text-align: left;
  background: rgba(255, 253, 248, 0.65);
  border: 1px solid var(--bc-border);
  border-radius: 12px;
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease;
}
.resource-button:hover {
  border-color: rgba(31, 111, 92, 0.26);
}
.resource-button.is-active {
  background: var(--bc-primary-soft);
  border-color: rgba(31, 111, 92, 0.38);
}
.resource-icon {
  display: inline-grid;
  place-items: center;
  width: 32px;
  height: 32px;
  color: var(--bc-primary);
  font-size: 15px;
  background: rgba(255, 253, 248, 0.75);
  border-radius: 9px;
}
.resource-button span:last-child {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.resource-button strong {
  font-size: 12.5px;
}
.resource-button small {
  color: var(--bc-muted);
  font-family: Consolas, monospace;
  font-size: 9.5px;
}
.import-content {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(240px, 0.9fr);
  gap: 18px;
  align-items: stretch;
}
.format-card {
  padding: 16px 18px;
  background: rgba(31, 42, 36, 0.026);
  border-radius: 13px;
}
.format-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.format-head .eyebrow {
  margin-bottom: 4px;
  font-size: 9px;
}
.format-head h3 {
  margin: 0;
  font-size: 15px;
}
.header-code {
  display: block;
  padding: 10px 12px;
  margin-top: 11px;
  overflow-x: auto;
  color: var(--bc-primary-deep);
  font-family: Consolas, 'Courier New', monospace;
  font-size: 11px;
  line-height: 1.6;
  white-space: nowrap;
  background: rgba(255, 253, 248, 0.75);
  border: 1px solid var(--bc-border);
  border-radius: 8px;
}
.header-note {
  margin: 10px 0 0;
  color: var(--bc-muted);
  font-size: 10.5px;
  line-height: 1.7;
}
.header-note code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
.format-hints {
  padding: 0;
  margin: 11px 0 0;
  list-style: none;
}
.format-hints li {
  position: relative;
  padding-left: 12px;
  margin-bottom: 4px;
  color: var(--bc-muted-light);
  font-size: 10px;
  line-height: 1.65;
}
.format-hints li::before {
  content: '';
  position: absolute;
  top: 6px;
  left: 1px;
  width: 4px;
  height: 4px;
  background: var(--bc-accent);
  border-radius: 50%;
}
.upload-box {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.csv-drop {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 157px;
  padding: 22px 15px;
  color: var(--bc-ink-soft);
  text-align: center;
  background: rgba(255, 253, 248, 0.55);
  border: 1px dashed rgba(31, 111, 92, 0.34);
  border-radius: 13px;
  cursor: pointer;
  transition: background 0.2s ease, border-color 0.2s ease;
}
.csv-drop:hover {
  background: var(--bc-primary-soft);
  border-color: var(--bc-primary);
}
.csv-drop.has-file {
  background: var(--bc-primary-soft);
  border-style: solid;
}
.drop-icon {
  margin-bottom: 9px;
  color: var(--bc-primary);
  font-size: 27px;
}
.csv-drop strong {
  max-width: 100%;
  overflow: hidden;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.csv-drop span {
  margin-top: 5px;
  color: var(--bc-muted);
  font-size: 10.5px;
}
.file-input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}
.file-error {
  margin: 9px 0 0;
  color: var(--bc-danger);
  font-size: 11px;
  line-height: 1.6;
}
.upload-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 11px;
}
.import-pretty-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding-top: 17px;
  margin-top: 19px;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
  border-top: 1px solid var(--bc-border);
}
.import-pretty-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.import-pretty-note p {
  margin: 0;
}
.import-result {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 15px 16px;
  margin-top: 20px;
  background: rgba(31, 111, 92, 0.07);
  border: 1px solid rgba(31, 111, 92, 0.17);
  border-radius: 12px;
}
.result-check {
  display: inline-grid;
  flex: none;
  place-items: center;
  width: 32px;
  height: 32px;
  color: var(--bc-primary);
  font-size: 17px;
  background: #fffdf8;
  border-radius: 50%;
}
.import-result > div {
  flex: 1;
}
.import-result h3 {
  margin: 0;
  font-size: 15px;
}
.import-result p {
  margin: 4px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.65;
}
.import-result p strong {
  color: var(--bc-primary-deep);
}
.import-result p span {
  display: block;
  color: var(--bc-muted-light);
  font-size: 10px;
}
@media (max-width: 850px) {
  .import-content {
    grid-template-columns: 1fr;
  }
  .import-panel {
    padding: 19px;
  }
  .panel-heading {
    flex-direction: column;
  }
}
@media (max-width: 600px) {
  .resource-switch {
    grid-template-columns: 1fr;
  }
  .format-head {
    flex-direction: column;
  }
  .import-result {
    align-items: flex-start;
    flex-wrap: wrap;
  }
  .import-result .el-button {
    margin-left: auto;
  }
}
</style>
