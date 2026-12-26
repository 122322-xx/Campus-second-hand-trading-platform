export const CONDITION_OPTIONS = [
  { value: 'NEW', label: '全新', description: '未拆封或未使用' },
  { value: 'LIKE_NEW', label: '近全新', description: '几乎无翻阅痕迹' },
  { value: 'GOOD', label: '成色良好', description: '少量笔记，整体整洁' },
  { value: 'FAIR', label: '有使用痕迹', description: '有笔记或正常使用痕迹' },
  { value: 'POOR', label: '明显磨损', description: '封面或内页磨损但可读' },
]

export const CONDITION_LABELS = Object.fromEntries(
  CONDITION_OPTIONS.map((item) => [item.value, item.label]),
)

export const CONDITION_TONES = {
  NEW: 'new',
  LIKE_NEW: 'like-new',
  GOOD: 'good',
  FAIR: 'fair',
  POOR: 'poor',
}

export const LISTING_STATUS_META = {
  AVAILABLE: { label: '在售', tone: 'success' },
  RESERVED: { label: '待确认', tone: 'warning' },
  CONFIRMED: { label: '已确认', tone: 'info' },
  COMPLETED: { label: '已成交', tone: 'neutral' },
  OFFLINE: { label: '已下架', tone: 'muted' },
}

export const ORDER_STATUS_META = {
  RESERVED: { label: '待卖家确认', tone: 'warning' },
  CONFIRMED: { label: '待线下完成', tone: 'info' },
  COMPLETED: { label: '已完成', tone: 'success' },
  CANCELLED: { label: '已取消', tone: 'muted' },
  EXPIRED: { label: '已过期', tone: 'danger' },
}

export const ORDER_STATUS_OPTIONS = [
  { value: 'RESERVED', label: '待卖家确认' },
  { value: 'CONFIRMED', label: '待线下完成' },
  { value: 'COMPLETED', label: '已完成' },
  { value: 'CANCELLED', label: '已取消' },
  { value: 'EXPIRED', label: '已过期' },
]

export const SORT_OPTIONS = [
  { value: 'latest', label: '最新发布' },
  { value: 'price_asc', label: '价格从低到高' },
  { value: 'price_desc', label: '价格从高到低' },
]

export const ROLE_LABELS = {
  STUDENT: '学生',
  ADMIN: '管理员',
  AUDITOR: '审计员',
}

const moneyFormatter = new Intl.NumberFormat('zh-CN', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const numberFormatter = new Intl.NumberFormat('zh-CN')

export function formatMoney(value) {
  const number = Number(value)
  return Number.isFinite(number) ? `¥${moneyFormatter.format(number)}` : '—'
}

export function formatNumber(value) {
  const number = Number(value)
  return Number.isFinite(number) ? numberFormatter.format(number) : '—'
}

export function formatDateTime(value) {
  if (!value) return '—'
  if (value instanceof Date) {
    return value
      .toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      })
      .replace(/\//g, '-')
  }
  return String(value).replace('T', ' ').replace(/\.\d+.*$/, '').slice(0, 16)
}

export function formatDate(value) {
  if (!value) return '—'
  return String(value).slice(0, 10)
}

export function conditionLabel(value) {
  return CONDITION_LABELS[value] || value || '未填写'
}

export function conditionTone(value) {
  return CONDITION_TONES[value] || 'good'
}

export function listingStatusLabel(value) {
  return LISTING_STATUS_META[value]?.label || value || '未知状态'
}

export function orderStatusLabel(value) {
  return ORDER_STATUS_META[value]?.label || value || '未知状态'
}

export function roleLabel(roles = []) {
  if (roles.includes('ADMIN')) return '管理员'
  if (roles.includes('AUDITOR')) return '审计员'
  if (roles.includes('STUDENT')) return '学生'
  return '访客'
}

export function shortBookTitle(title = '') {
  return String(title)
    .replace(/[（(][^）)]*[）)]/g, '')
    .trim() || String(title)
}

export function bookInitials(title = '') {
  const short = shortBookTitle(title).replace(/\s+/g, ' ')
  return Array.from(short).slice(0, 2).join('') || '书'
}

const COVER_TONES = ['sage', 'clay', 'ink', 'mustard', 'plum', 'ocean', 'moss']

export function coverTone(text = '') {
  let hash = 0
  for (const char of String(text)) {
    hash = (hash * 31 + char.codePointAt(0)) % 1000003
  }
  return COVER_TONES[Math.abs(hash) % COVER_TONES.length]
}

export function clampText(value, max = 64) {
  return Array.from(String(value || '')).slice(0, max).join('')
}

export function parseDate(value) {
  if (!value) return null
  const normalized = String(value).replace(' ', 'T')
  const date = new Date(normalized)
  return Number.isNaN(date.getTime()) ? null : date
}

export function randomIdempotencyKey() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  const bytes = new Uint8Array(16)
  globalThis.crypto?.getRandomValues?.(bytes)
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('')
}
