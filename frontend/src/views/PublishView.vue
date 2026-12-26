<template>
  <div class="publish-page">
    <div class="container">
      <PageHeader
        eyebrow="PUBLISH A BOOK"
        title="把读完的教材，交给下一位同学"
        description="选一本已经存在于书目的教材，写清成色、价格和交易校区。发布后可以在「我的挂牌」中改价或下架。"
      >
        <template #actions>
          <router-link class="history-link" to="/my-listings">我的挂牌</router-link>
        </template>
      </PageHeader>

      <div class="publish-grid">
        <el-form
          ref="formRef"
          class="publish-form"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent="submit"
        >
          <section class="panel form-section">
            <div class="section-heading">
              <span class="section-number">01</span>
              <div>
                <h2>这是哪本教材？</h2>
                <p>从书目中选择，同一个 ISBN 会被统一管理。</p>
              </div>
            </div>
              <el-form-item label="书目" prop="book_id">
                <el-select
                  v-model="form.book_id"
                  class="book-select"
                  filterable
                  remote
                  clearable
                  :remote-method="remoteSearchBooks"
                  :loading="bookLoading"
                  :reserve-keyword="false"
                  placeholder="搜索书名、作者、课程或 ISBN"
                  @change="onBookSelected"
                >
                  <el-option
                    v-for="book in bookOptions"
                    :key="book.book_id"
                    :label="bookOptionLabel(book)"
                    :value="book.book_id"
                  >
                    <div class="book-option">
                      <strong>{{ book.title }}</strong>
                      <span>{{ book.author }} · {{ book.course_code }} · {{ book.isbn }}</span>
                    </div>
                  </el-option>
                </el-select>
                <p v-if="bookError" class="field-error">{{ bookError }}</p>
                <p v-if="selectedBook" class="book-selected-line">
                  {{ selectedBook.course_name }} · {{ selectedBook.category_name }} · ISBN {{ selectedBook.isbn }}
                </p>
                <p v-else class="field-hint">没有找到的书目需要管理员在验收中心维护。</p>
              </el-form-item>
          </section>

          <section class="panel form-section">
            <div class="section-heading">
              <span class="section-number">02</span>
              <div>
                <h2>成色与价格</h2>
                <p>价格使用人民币元，最多两位小数，售价不能超过原价。</p>
              </div>
            </div>
              <el-form-item label="成色" prop="condition_grade">
                <div class="condition-grid" role="radiogroup" aria-label="教材成色">
                  <button
                    v-for="item in CONDITION_OPTIONS"
                    :key="item.value"
                    type="button"
                    class="condition-option"
                    :class="{ 'is-active': form.condition_grade === item.value }"
                    role="radio"
                    :aria-checked="form.condition_grade === item.value"
                    @click="selectCondition(item.value)"
                  >
                    <span class="condition-radio"></span>
                    <strong>{{ item.label }}</strong>
                    <small>{{ item.description }}</small>
                  </button>
                </div>
              </el-form-item>
              <div class="price-grid">
                <el-form-item label="原价" prop="original_price">
                  <el-input-number
                    v-model="form.original_price"
                    :controls="false"
                    :min="0.01"
                    :max="99999.99"
                    :precision="2"
                    :step="0.01"
                    :value-on-clear="null"
                    placeholder="0.00"
                    aria-label="原价"
                  />
                </el-form-item>
                <el-form-item label="售价" prop="sale_price">
                  <el-input-number
                    v-model="form.sale_price"
                    :controls="false"
                    :min="0.01"
                    :max="99999.99"
                    :precision="2"
                    :step="0.01"
                    :value-on-clear="null"
                    placeholder="0.00"
                    aria-label="售价"
                  />
                </el-form-item>
              </div>
          </section>

          <section class="panel form-section">
            <div class="section-heading">
              <span class="section-number">03</span>
              <div>
                <h2>交易信息</h2>
                <p>告诉买家在哪个校区、什么时候方便见面。</p>
              </div>
            </div>
              <el-form-item label="交易校区" prop="campus">
                <el-input v-model="form.campus" maxlength="50" size="large" placeholder="例如：东校区" />
              </el-form-item>
              <el-form-item label="成色与交易说明" prop="description">
                <el-input
                  v-model="form.description"
                  type="textarea"
                  :rows="5"
                  resize="vertical"
                  maxlength="2000"
                  show-word-limit
                  placeholder="有没有笔记、是否缺页、什么时候方便见面……"
                />
              </el-form-item>
          </section>

          <section class="panel form-section">
            <div class="section-heading">
              <span class="section-number">04</span>
              <div>
                <h2>图片地址（可选）</h2>
                <p>最多 8 个公开可访问的 HTTP(S) 图片地址，留空也可以发布。</p>
              </div>
            </div>
              <el-form-item label="教材图片" prop="photos">
                <div v-if="form.photos.length" class="photo-list">
                  <div v-for="(photo, index) in form.photos" :key="index" class="photo-row">
                    <span class="photo-index">{{ String(index + 1).padStart(2, '0') }}</span>
                    <el-input v-model="form.photos[index]" placeholder="https://example.com/book.jpg" />
                    <el-button circle text aria-label="移除图片" @click="removePhoto(index)">
                      <el-icon><Close /></el-icon>
                    </el-button>
                  </div>
                </div>
                <el-button v-if="form.photos.length < 8" plain :icon="Plus" @click="addPhoto">添加图片地址</el-button>
              </el-form-item>
          </section>

          <div v-if="submitError" class="submit-error" role="alert">
            <el-icon><WarningFilled /></el-icon>
            {{ submitError }}
          </div>

          <div class="form-actions">
            <el-button type="primary" size="large" native-type="submit" :loading="submitting">
              {{ submitting ? '正在发布…' : '发布教材' }}
            </el-button>
            <el-button size="large" native-type="button" @click="resetForm">重新填写</el-button>
            <span class="form-promise">发布后状态为在售，可在「我的挂牌」中随时改价或下架。</span>
          </div>
        </el-form>

        <aside class="preview-column" aria-label="发布预览">
          <div class="preview-card">
            <div class="preview-head">
              <span class="source-pill"><el-icon><View /></el-icon>发布预览</span>
              <span>{{ selectedBook ? '书目已选' : '等待选择书目' }}</span>
            </div>
            <div class="preview-cover">
              <BookCover
                :title="selectedBook?.title || '等待一本好教材'"
                :author="selectedBook?.author || '选择书目后显示作者'"
                size="lg"
              />
            </div>
            <div class="preview-copy">
              <p>{{ selectedBook?.course_name || '课程信息' }}</p>
              <h3>{{ selectedBook?.title || '标题会显示在这里' }}</h3>
              <span>{{ selectedBook?.author || '作者' }}</span>
              <div class="preview-tags">
                <span class="preview-condition">{{ conditionLabel(form.condition_grade) }}</span>
                <span>{{ form.campus || '校区待填写' }}</span>
              </div>
              <div class="preview-price">
                <strong>{{ previewPrice }}</strong>
                <span>发布售价</span>
              </div>
              <div class="preview-seller">
                <span class="seller-initial">{{ sellerInitial }}</span>
                <div>
                  <small>发布者</small>
                  <strong>{{ sellerName }}</strong>
                </div>
              </div>
            </div>
          </div>
          <div class="preview-note">
            <el-icon><InfoFilled /></el-icon>
            <p>同一本教材同一时间只保留一个有效预约。建议售价参考「数据洞察」中的课程成交价。</p>
          </div>
          <router-link class="preview-link" to="/insights">
            去看看课程成交价
            <el-icon><ArrowRight /></el-icon>
          </router-link>
        </aside>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowRight,
  Close,
  InfoFilled,
  Plus,
  View,
  WarningFilled,
} from '@element-plus/icons-vue'
import BookCover from '@/components/BookCover.vue'
import PageHeader from '@/components/PageHeader.vue'
import { catalogApi, listingApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuth } from '@/stores/auth'
import {
  CONDITION_OPTIONS,
  conditionLabel,
  formatMoney,
} from '@/utils/format'

const router = useRouter()
const auth = useAuth()

const formRef = ref(null)
const form = reactive({
  book_id: null,
  condition_grade: 'GOOD',
  original_price: null,
  sale_price: null,
  campus: auth.state.user?.campus || '',
  description: '',
  photos: [],
})

const selectedBook = ref(null)
const bookOptions = ref([])
const bookLoading = ref(false)
const bookError = ref('')
const submitting = ref(false)
const submitError = ref('')
const bookCache = new Map()

let searchTimer = null
let searchSequence = 0

const sellerName = computed(() => auth.state.user?.nickname || '我')
const sellerInitial = computed(() => Array.from(sellerName.value)[0] || '我')
const previewPrice = computed(() => {
  const number = Number(form.sale_price)
  return Number.isFinite(number) && number > 0 ? formatMoney(number) : '待填写'
})

const validateOriginalPrice = (_rule, value, callback) => {
  if (value === null || value === undefined || value === '') {
    callback(new Error('请输入原价'))
    return
  }
  if (Number(value) <= 0) callback(new Error('原价必须大于 0'))
  else callback()
}

const validateSalePrice = (_rule, value, callback) => {
  if (value === null || value === undefined || value === '') {
    callback(new Error('请输入售价'))
    return
  }
  if (Number(value) <= 0) {
    callback(new Error('售价必须大于 0'))
  } else if (form.original_price !== null && Number(value) > Number(form.original_price)) {
    callback(new Error('售价不能超过原价'))
  } else {
    callback()
  }
}

const validatePhotos = (_rule, value, callback) => {
  if (!Array.isArray(value)) {
    callback(new Error('图片地址格式不正确'))
    return
  }
  if (value.length > 8) {
    callback(new Error('最多添加 8 个图片地址'))
    return
  }
  const invalid = value.filter((item) => item && !/^https?:\/\/\S+$/i.test(item.trim()))
  if (invalid.length) callback(new Error('图片地址必须以 http:// 或 https:// 开头'))
  else callback()
}

const rules = {
  book_id: [{ required: true, message: '请选择一本教材', trigger: 'change' }],
  condition_grade: [{ required: true, message: '请选择成色', trigger: 'change' }],
  original_price: [{ validator: validateOriginalPrice, trigger: 'change' }],
  sale_price: [{ validator: validateSalePrice, trigger: 'change' }],
  campus: [
    { required: true, message: '请填写交易校区', trigger: 'blur' },
    { min: 1, max: 50, message: '校区最多 50 个字', trigger: 'blur' },
  ],
  description: [{ max: 2000, message: '说明最多 2000 个字', trigger: 'blur' }],
  photos: [{ validator: validatePhotos, trigger: 'change' }],
}

function bookOptionLabel(book) {
  return `${book.title} · ${book.author} · ${book.isbn}`
}

function rememberBooks(books) {
  for (const book of books) bookCache.set(book.book_id, book)
}

function mergeSelectedBook(options) {
  const list = [...options]
  if (selectedBook.value && !list.some((book) => book.book_id === selectedBook.value.book_id)) {
    list.unshift(selectedBook.value)
  }
  return list
}

async function fetchBooks(query = '') {
  const sequence = ++searchSequence
  bookLoading.value = true
  bookError.value = ''
  try {
    const data = await catalogApi.books({ q: query.trim(), page_size: 30 })
    if (sequence !== searchSequence) return
    const books = data.items || []
    rememberBooks(books)
    bookOptions.value = mergeSelectedBook(books)
    if (selectedBook.value && books.length) {
      const matched = books.find((book) => book.book_id === selectedBook.value.book_id)
      if (matched) selectedBook.value = matched
    }
  } catch (error) {
    if (sequence !== searchSequence) return
    bookOptions.value = mergeSelectedBook([])
    bookError.value = getErrorMessage(error, '书目搜索失败，请稍后重试')
  } finally {
    if (sequence === searchSequence) bookLoading.value = false
  }
}

function remoteSearchBooks(query) {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => fetchBooks(query), 260)
}

function onBookSelected(id) {
  selectedBook.value = id ? bookOptions.value.find((book) => book.book_id === id) || bookCache.get(id) || null : null
  if (selectedBook.value) formRef.value?.validateField('book_id').catch(() => {})
}

function selectCondition(value) {
  form.condition_grade = value
  formRef.value?.validateField('condition_grade').catch(() => {})
}

function addPhoto() {
  if (form.photos.length >= 8) return
  form.photos.push('')
}

function removePhoto(index) {
  form.photos.splice(index, 1)
  formRef.value?.validateField('photos').catch(() => {})
}

function resetForm() {
  form.book_id = null
  form.condition_grade = 'GOOD'
  form.original_price = null
  form.sale_price = null
  form.campus = auth.state.user?.campus || ''
  form.description = ''
  form.photos = []
  selectedBook.value = null
  submitError.value = ''
  formRef.value?.clearValidate()
  fetchBooks('')
}

async function submit() {
  if (submitting.value) return
  submitError.value = ''
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  const photos = form.photos.map((item) => item.trim()).filter(Boolean)
  if (photos.length > 8) {
    submitError.value = '最多添加 8 个图片地址'
    return
  }
  submitting.value = true
  try {
    const listing = await listingApi.create({
      book_id: form.book_id,
      condition_grade: form.condition_grade,
      original_price: Number(form.original_price).toFixed(2),
      sale_price: Number(form.sale_price).toFixed(2),
      campus: form.campus.trim(),
      description: form.description.trim() || null,
      photos,
    })
    ElMessage.success('教材发布成功')
    await router.push({ name: 'listing-detail', params: { id: listing.listing_id } })
  } catch (error) {
    const message = getErrorMessage(error, '发布失败，请稍后重试')
    submitError.value = message
    ElMessage.error(message)
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchBooks('')
})

onBeforeUnmount(() => {
  window.clearTimeout(searchTimer)
})
</script>

<style scoped>
.publish-page {
  padding: 44px 0 78px;
}
.history-link {
  color: var(--bc-primary);
  font-size: 13px;
  font-weight: 700;
}
.publish-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(290px, 0.8fr);
  align-items: start;
  gap: 36px;
}
.publish-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
}
.form-section {
  padding: 25px 27px 19px;
}
.section-heading {
  display: flex;
  gap: 14px;
  margin-bottom: 23px;
}
.section-number {
  display: grid;
  flex: none;
  place-items: center;
  width: 34px;
  height: 34px;
  color: var(--bc-primary);
  font-family: Georgia, serif;
  font-size: 12px;
  border: 1px solid rgba(31, 111, 92, 0.2);
  border-radius: 50%;
}
.section-heading h2 {
  margin: 0;
  font-size: 22px;
}
.section-heading p {
  margin: 5px 0 0;
  color: var(--bc-muted);
  font-size: 12px;
  line-height: 1.7;
}
.form-section :deep(.el-form-item) {
  margin-bottom: 16px;
}
.form-section :deep(.el-form-item:last-child) {
  margin-bottom: 0;
}
.book-select {
  width: 100%;
}
.book-option {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 4px 0;
  line-height: 1.4;
}
.book-option strong {
  font-size: 13px;
}
.book-option span {
  color: var(--bc-muted);
  font-size: 11px;
}
.field-hint,
.field-error {
  margin: 5px 0 0;
  font-size: 11px;
  line-height: 1.6;
}
.field-hint {
  color: var(--bc-muted-light);
}
.field-error {
  color: var(--bc-danger);
}
.book-selected-line {
  margin: 6px 0 0;
  color: var(--bc-primary);
  font-size: 12px;
}
.condition-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 9px;
  width: 100%;
}
.condition-option {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  min-height: 94px;
  padding: 13px 11px;
  color: var(--bc-ink-soft);
  font: inherit;
  text-align: left;
  background: rgba(255, 253, 248, 0.68);
  border: 1px solid var(--bc-border);
  border-radius: 12px;
  cursor: pointer;
  transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease;
}
.condition-option:hover {
  border-color: rgba(31, 111, 92, 0.3);
  transform: translateY(-1px);
}
.condition-option.is-active {
  background: var(--bc-primary-soft);
  border-color: rgba(31, 111, 92, 0.45);
  box-shadow: 0 0 0 2px rgba(31, 111, 92, 0.06);
}
.condition-radio {
  display: inline-block;
  width: 13px;
  height: 13px;
  border: 1px solid rgba(31, 42, 36, 0.35);
  border-radius: 50%;
}
.condition-option.is-active .condition-radio {
  border: 4px solid var(--bc-primary);
  background: #fffdf8;
}
.condition-option strong {
  font-size: 12px;
  line-height: 1.2;
}
.condition-option small {
  color: var(--bc-muted);
  font-size: 10px;
  line-height: 1.55;
}
.price-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.price-grid :deep(.el-input-number) {
  width: 100%;
}
.photo-list {
  display: flex;
  flex-direction: column;
  gap: 9px;
  width: 100%;
  margin-bottom: 12px;
}
.photo-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.photo-index {
  flex: none;
  color: var(--bc-muted-light);
  font-family: Georgia, serif;
  font-size: 12px;
}
.photo-row :deep(.el-input) {
  flex: 1;
}
.submit-error {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 12px 14px;
  color: #9d3d37;
  font-size: 13px;
  background: #faecea;
  border: 1px solid #efc9c4;
  border-radius: 11px;
}
.form-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 0 3px;
}
.form-promise {
  color: var(--bc-muted-light);
  font-size: 11px;
}
.preview-column {
  position: sticky;
  top: 100px;
}
.preview-card {
  padding: 15px 15px 20px;
  background: rgba(255, 253, 248, 0.84);
  border: 1px solid var(--bc-border);
  border-radius: var(--bc-radius-md);
  box-shadow: var(--bc-shadow-md);
}
.preview-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 2px 3px 15px;
  color: var(--bc-muted-light);
  font-size: 11px;
}
.preview-cover {
  max-width: 260px;
  margin: 0 auto;
  transform: rotate(-1.4deg);
}
.preview-copy {
  padding: 19px 5px 0;
  text-align: center;
}
.preview-copy p {
  margin: 0;
  color: var(--bc-primary);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.08em;
}
.preview-copy h3 {
  margin: 8px 0 0;
  font-size: 21px;
  line-height: 1.4;
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}
.preview-copy > span {
  display: block;
  margin-top: 6px;
  color: var(--bc-muted);
  font-size: 12px;
}
.preview-tags {
  display: flex;
  justify-content: center;
  gap: 6px;
  margin-top: 13px;
  color: var(--bc-ink-soft);
  font-size: 11px;
}
.preview-tags span {
  padding: 4px 8px;
  background: rgba(31, 42, 36, 0.045);
  border-radius: 6px;
}
.preview-tags .preview-condition {
  color: var(--bc-primary-deep);
  background: var(--bc-primary-soft);
  font-weight: 700;
}
.preview-price {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8px;
  margin-top: 20px;
}
.preview-price strong {
  color: var(--bc-accent-strong);
  font-family: var(--bc-font-heading);
  font-size: 31px;
  line-height: 1;
}
.preview-price span {
  color: var(--bc-muted);
  font-size: 11px;
}
.preview-seller {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 9px;
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px solid var(--bc-border);
}
.seller-initial {
  display: inline-grid;
  place-items: center;
  width: 30px;
  height: 30px;
  color: #fff8ec;
  font-family: var(--bc-font-heading);
  font-size: 14px;
  background: linear-gradient(145deg, #3c8c76, #1c594a);
  border-radius: 50%;
}
.preview-seller div {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  line-height: 1.3;
}
.preview-seller small {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.preview-seller strong {
  font-size: 12px;
}
.preview-note {
  display: flex;
  gap: 8px;
  padding: 16px 4px 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.7;
}
.preview-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.preview-note p {
  margin: 0;
}
.preview-link {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 14px 4px 0;
  color: var(--bc-primary);
  font-size: 12px;
  font-weight: 700;
}
@media (max-width: 1000px) {
  .publish-grid {
    grid-template-columns: 1fr;
  }
  .preview-column {
    position: static;
    order: -1;
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    align-items: center;
    gap: 20px;
  }
  .preview-note,
  .preview-link {
    display: none;
  }
  .preview-card {
    display: flex;
    align-items: center;
    gap: 20px;
    max-width: 580px;
  }
  .preview-head {
    display: none;
  }
  .preview-cover {
    flex: 0 0 150px;
    max-width: 150px;
    margin: 0;
  }
  .preview-copy {
    padding: 0;
    text-align: left;
  }
  .preview-copy h3 {
    font-size: 18px;
  }
  .preview-tags,
  .preview-price,
  .preview-seller {
    justify-content: flex-start;
  }
  .preview-price {
    margin-top: 14px;
  }
  .preview-seller {
    margin-top: 15px;
    padding-top: 12px;
  }
}
@media (max-width: 760px) {
  .publish-page {
    padding-top: 30px;
  }
  .condition-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .condition-option:last-child {
    grid-column: 1 / -1;
  }
  .preview-column {
    display: block;
  }
  .preview-card {
    display: none;
  }
}
@media (max-width: 520px) {
  .form-section {
    padding: 21px 18px 17px;
  }
  .price-grid {
    grid-template-columns: 1fr;
    gap: 0;
  }
  .form-promise {
    flex-basis: 100%;
  }
}
</style>
