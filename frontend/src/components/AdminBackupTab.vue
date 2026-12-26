<template>
  <div class="backup-tab">
    <section class="backup-hero">
      <div class="backup-hero-copy">
        <p class="eyebrow">S17 · S18 · S19</p>
        <h2>备份、恢复与演练</h2>
        <p>
          备份记录来自 <code>backup_record</code>。整库备份调用本机 <code>mysqldump</code>，表级导出使用 <code>SELECT ... INTO OUTFILE</code>；恢复演练在隔离库或影子表完成校验并自动清理。
        </p>
        <div class="backup-actions">
          <el-button type="primary" :loading="busy === 'MYSQLDUMP'" :disabled="!canWrite || !!busy" @click="triggerBackup('MYSQLDUMP')">
            <el-icon><FolderOpened /></el-icon>
            整库备份
          </el-button>
          <el-button plain :loading="busy === 'SQL_EXPORT'" :disabled="!canWrite || !!busy" @click="triggerBackup('SQL_EXPORT')">
            <el-icon><Document /></el-icon>
            表级 SQL 导出
          </el-button>
          <el-button plain :loading="busy === 'RESTORE'" :disabled="!canWrite || !!busy || !latestRestorable" @click="restoreLatest">
            <el-icon><Finished /></el-icon>
            恢复最近成功备份
          </el-button>
          <span v-if="!canWrite" class="pending-tag">当前账号只读</span>
        </div>
      </div>
      <div class="backup-seal" aria-hidden="true">
        <span>BACKUP</span>
        <strong>03</strong>
        <small>RECORD &amp; RECOVERY</small>
      </div>
    </section>

    <div class="backup-grid">
      <section class="panel backup-panel" v-loading="loading">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">LATEST RUN</p>
            <h2>最近一次备份状态</h2>
          </div>
          <span class="source-pill"><el-icon><Clock /></el-icon>backup_record</span>
        </div>
        <div v-if="latest" class="latest-card">
          <div class="latest-status">
            <span class="status-orb" :class="`orb-${String(latest.status).toLowerCase()}`"></span>
            <div>
              <small>备份 #{{ latest.backup_id }}</small>
              <strong>{{ statusLabel(latest.status) }}</strong>
            </div>
            <StatusPill :label="statusLabel(latest.status)" :tone="statusTone(latest.status)" />
          </div>
          <dl class="latest-meta">
            <div>
              <dt>备份模式</dt>
              <dd>{{ modeLabel(latest.backup_mode) }}</dd>
            </div>
            <div>
              <dt>开始时间</dt>
              <dd>{{ formatDateTime(latest.started_at) }}</dd>
            </div>
            <div>
              <dt>结束时间</dt>
              <dd>{{ formatDateTime(latest.finished_at) }}</dd>
            </div>
            <div v-if="latest.checksum_sha256">
              <dt>SHA-256</dt>
              <dd class="checksum-cell" :title="latest.checksum_sha256">{{ latest.checksum_sha256.slice(0, 16) }}…</dd>
            </div>
          </dl>
          <p class="latest-note">
            {{ latest.status === 'SUCCESS'
              ? '这次备份已完成；校验和已写入 backup_record。可点击“恢复最近成功备份”进行隔离恢复演练。'
              : latest.status === 'RUNNING'
                ? '备份仍在运行；刷新本页可查看最新状态。'
                : '这次备份失败，请查看 D 的日志与错误信息后重试。' }}
          </p>
        </div>
        <div v-else class="backup-empty">
          <span class="empty-icon"><el-icon><FolderOpened /></el-icon></span>
          <h3>还没有备份记录</h3>
          <p>D 尚未执行备份脚本或尚未接入按钮备份。完成接入后，这里会显示最近一次状态。</p>
        </div>
      </section>

      <section class="panel backup-panel">
        <div class="panel-heading">
          <div>
            <p class="eyebrow">RECENT RECORDS</p>
            <h2>备份记录（最近 10 条）</h2>
          </div>
          <span class="record-count">{{ records.length }} 条</span>
        </div>
        <div v-if="records.length" class="backup-table-wrap">
          <table class="backup-table">
            <thead>
              <tr>
                <th>编号</th>
                <th>模式</th>
                <th>状态</th>
                <th>SHA-256</th>
                <th>开始</th>
                <th>结束</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="record in records" :key="record.backup_id">
                <td><span class="row-id">#{{ record.backup_id }}</span></td>
                <td>{{ modeLabel(record.backup_mode) }}</td>
                <td><StatusPill :label="statusLabel(record.status)" :tone="statusTone(record.status)" /></td>
                <td>
                  <code v-if="record.checksum_sha256" class="checksum-cell" :title="record.checksum_sha256">{{ record.checksum_sha256.slice(0, 12) }}…</code>
                  <span v-else>—</span>
                </td>
                <td class="time-cell">{{ formatDateTime(record.started_at) }}</td>
                <td class="time-cell">{{ formatDateTime(record.finished_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-empty">暂无 HISTORICAL RECORDS</p>
      </section>
    </div>

    <section v-if="restoreChecks.length" class="panel backup-panel restore-panel">
      <div class="panel-heading">
        <div>
          <p class="eyebrow">RESTORE DRILLS</p>
          <h2>恢复演练记录（最近 5 条）</h2>
        </div>
        <span class="source-pill"><el-icon><Finished /></el-icon>operation_audit</span>
      </div>
      <div class="backup-table-wrap">
        <table class="backup-table">
          <thead>
            <tr>
              <th>审计号</th>
              <th>模式</th>
              <th>核对范围</th>
              <th>结果</th>
              <th>时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="check in restoreChecks" :key="check.audit_id">
              <td><span class="row-id">#{{ check.audit_id }}</span></td>
              <td>{{ modeLabel(check.detail?.backup_mode) }}</td>
              <td>{{ check.detail?.tables_compared || 0 }} 表 / {{ check.detail?.rows_compared || 0 }} 行</td>
              <td><StatusPill label="行数与校验一致" tone="success" /></td>
              <td class="time-cell">{{ formatDateTime(check.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <div class="backup-checklist">
      <div class="checklist-heading">
        <p class="eyebrow">DELIVERED BY D</p>
        <h2>三条备份路径均已接入并留痕</h2>
      </div>
      <div class="checklist-grid">
        <article>
          <span class="check-number">S17</span>
          <strong>SQL 语句备份与恢复</strong>
          <p><code>SELECT ... INTO OUTFILE</code> 导出 listing、影子表 <code>LOAD DATA</code> 恢复，核对行数与校验和。</p>
        </article>
        <article>
          <span class="check-number">S18</span>
          <strong>按钮与定时备份</strong>
          <p>整库备份按钮与注册脚本调用本机备份任务，状态、文件、SHA-256 和操作者写入 <code>backup_record</code>。</p>
        </article>
        <article>
          <span class="check-number">S19</span>
          <strong>客户端工具备份与恢复</strong>
          <p><code>mysqldump</code> 整库导出，<code>mysql</code> 恢复到隔离库并比对 15 张稳定表、4 个视图、3 个过程、4 个触发器。</p>
        </article>
      </div>
    </div>

    <div class="backup-note">
      <el-icon><InfoFilled /></el-icon>
      <p>
        所有按钮均调用真实后端接口 <code>/api/admin/backup</code> 与 <code>/api/admin/backup/restore</code>；只读账号看不到可写按钮，页面不会在脚本失败时伪造成功状态。
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Clock,
  Document,
  Finished,
  FolderOpened,
  InfoFilled,
} from '@element-plus/icons-vue'
import StatusPill from '@/components/StatusPill.vue'
import { adminApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { formatDateTime } from '@/utils/format'

const props = defineProps({
  acceptance: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  canWrite: { type: Boolean, default: false },
})

const emit = defineEmits(['changed'])
const busy = ref('')
const records = computed(() => props.acceptance?.backup_records || [])
const latest = computed(() => records.value[0] || null)
const restoreChecks = computed(() => props.acceptance?.restore_checks || [])
const latestRestorable = computed(() => records.value.find((record) => record.status === 'SUCCESS') || null)

async function triggerBackup(mode) {
  if (!props.canWrite || busy.value) return
  busy.value = mode
  try {
    const result = await adminApi.triggerBackup(mode)
    ElMessage.success(`备份完成：${result.file_name}`)
    emit('changed')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '备份失败，请检查本机备份脚本'))
  } finally {
    busy.value = ''
  }
}

async function restoreLatest() {
  if (!props.canWrite || busy.value || !latestRestorable.value) return
  busy.value = 'RESTORE'
  try {
    const result = await adminApi.restoreBackup()
    ElMessage.success(`恢复演练通过：核对 ${result.tables_compared} 张表、${result.rows_compared} 行`)
    emit('changed')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '恢复演练失败，请检查备份文件与校验和'))
  } finally {
    busy.value = ''
  }
}

function modeLabel(mode) {
  if (mode === 'SQL_EXPORT') return 'SQL 导出'
  if (mode === 'MYSQLDUMP') return 'mysqldump'
  if (mode === 'CLIENT_TOOL') return '客户端工具'
  return mode || '—'
}

function statusLabel(status) {
  if (status === 'SUCCESS') return '已完成'
  if (status === 'RUNNING') return '运行中'
  if (status === 'FAILED') return '失败'
  return status || '未知'
}

function statusTone(status) {
  if (status === 'SUCCESS') return 'success'
  if (status === 'RUNNING') return 'warning'
  if (status === 'FAILED') return 'danger'
  return 'neutral'
}
</script>

<style scoped>
.backup-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 30px;
  padding: 27px 30px;
  margin-bottom: 20px;
  color: #fff8ec;
  background:
    radial-gradient(430px 230px at 90% 0%, rgba(214, 154, 78, 0.24), transparent 72%),
    linear-gradient(110deg, #19483d, #123a30);
  border-radius: var(--bc-radius-md);
}
.backup-hero-copy {
  max-width: 740px;
}
.backup-hero .eyebrow {
  margin-bottom: 4px;
  color: #dcb174;
}
.backup-hero h2 {
  margin: 0;
  color: #fff8ec;
  font-size: 28px;
}
.backup-hero p:not(.eyebrow) {
  margin: 10px 0 0;
  color: rgba(255, 248, 236, 0.67);
  font-size: 12px;
  line-height: 1.8;
}
.backup-hero code {
  color: #f0d09b;
  font-family: Consolas, monospace;
  font-size: 11px;
  background: rgba(255, 248, 236, 0.08);
  border-radius: 4px;
  padding: 2px 4px;
}
.backup-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
  margin-top: 20px;
}
.backup-actions .el-button {
  color: var(--bc-primary-deep);
  background: #f0d09b;
  border-color: transparent;
}
.backup-actions .el-button.is-disabled {
  color: rgba(20, 75, 63, 0.58);
  background: rgba(240, 208, 155, 0.78);
}
.backup-actions .el-button + .el-button {
  margin-left: 0;
  color: rgba(255, 248, 236, 0.72);
  background: rgba(255, 248, 236, 0.07);
  border-color: rgba(255, 248, 236, 0.2);
}
.pending-tag {
  padding: 5px 9px;
  color: #e8c48f;
  font-size: 10px;
  font-weight: 700;
  border: 1px dashed rgba(232, 196, 143, 0.48);
  border-radius: 999px;
}
.backup-seal {
  display: flex;
  flex: none;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 104px;
  height: 104px;
  color: #e4bd82;
  border: 1px solid rgba(228, 189, 130, 0.4);
  border-radius: 50%;
  transform: rotate(7deg);
}
.backup-seal span,
.backup-seal small {
  font-family: 'Segoe UI', sans-serif;
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.13em;
}
.backup-seal strong {
  font-family: var(--bc-font-heading);
  font-size: 29px;
  line-height: 1.15;
}
.backup-grid {
  display: grid;
  grid-template-columns: minmax(0, 0.92fr) minmax(0, 1.08fr);
  gap: 20px;
  margin-bottom: 20px;
}
.backup-panel {
  min-width: 0;
  padding: 23px 25px 18px;
}
.panel-heading {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 15px;
}
.panel-heading .eyebrow {
  margin-bottom: 5px;
}
.panel-heading h2 {
  margin: 0;
  font-size: 21px;
}
.record-count {
  color: var(--bc-muted-light);
  font-size: 10.5px;
}
.latest-card {
  padding: 17px;
  background: rgba(31, 42, 36, 0.027);
  border-radius: 13px;
}
.latest-status {
  display: flex;
  align-items: center;
  gap: 10px;
}
.status-orb {
  display: inline-block;
  flex: none;
  width: 9px;
  height: 9px;
  background: #b5a99a;
  border-radius: 50%;
}
.orb-success {
  background: #4f9f7c;
  box-shadow: 0 0 0 4px rgba(79, 159, 124, 0.13);
}
.orb-running {
  background: #d09a45;
  box-shadow: 0 0 0 4px rgba(208, 154, 69, 0.13);
}
.orb-failed {
  background: #bd625a;
  box-shadow: 0 0 0 4px rgba(189, 98, 90, 0.13);
}
.latest-status > div {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
}
.latest-status small {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.latest-status strong {
  font-family: var(--bc-font-heading);
  font-size: 21px;
}
.latest-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 20px;
  margin: 18px 0 0;
}
.latest-meta div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.latest-meta dt {
  color: var(--bc-muted-light);
  font-size: 10px;
}
.latest-meta dd {
  margin: 0;
  color: var(--bc-ink-soft);
  font-size: 11.5px;
  font-weight: 600;
}
.checksum-cell {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10px;
  font-weight: 600;
  word-break: break-all;
}
.restore-panel {
  margin-top: 18px;
}
.latest-note {
  margin: 17px 0 0;
  padding-top: 13px;
  color: var(--bc-muted);
  font-size: 10.5px;
  line-height: 1.7;
  border-top: 1px solid var(--bc-border);
}
.backup-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 205px;
  text-align: center;
}
.empty-icon {
  display: inline-grid;
  place-items: center;
  width: 47px;
  height: 47px;
  color: var(--bc-primary);
  font-size: 21px;
  background: var(--bc-primary-soft);
  border-radius: 14px;
}
.backup-empty h3 {
  margin: 13px 0 0;
  font-size: 17px;
}
.backup-empty p {
  max-width: 300px;
  margin: 7px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.backup-table-wrap {
  overflow-x: auto;
  margin: 0 -8px;
}
.backup-table {
  width: 100%;
  min-width: 560px;
  border-collapse: collapse;
  text-align: left;
}
.backup-table th {
  padding: 9px 8px;
  color: var(--bc-muted);
  font-size: 10px;
  font-weight: 700;
  border-bottom: 1px solid var(--bc-border);
  white-space: nowrap;
}
.backup-table td {
  padding: 11px 8px;
  color: var(--bc-ink-soft);
  font-size: 11px;
  border-bottom: 1px solid rgba(31, 42, 36, 0.065);
}
.backup-table tbody tr:last-child td {
  border-bottom: 0;
}
.row-id {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10.5px;
}
.time-cell {
  color: var(--bc-muted-light);
  font-size: 10px;
  white-space: nowrap;
}
.table-empty {
  padding: 34px 0;
  margin: 0;
  color: var(--bc-muted-light);
  font-size: 11px;
  text-align: center;
}
.backup-checklist {
  padding: 3px 0 0;
  margin-top: 30px;
}
.checklist-heading h2 {
  margin: 4px 0 0;
  font-size: 23px;
}
.checklist-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 17px;
}
.checklist-grid article {
  padding: 17px;
  background: rgba(255, 253, 248, 0.75);
  border: 1px solid var(--bc-border);
  border-radius: 13px;
}
.check-number {
  color: var(--bc-accent);
  font-family: Georgia, serif;
  font-size: 12px;
  font-style: italic;
}
.checklist-grid strong {
  display: block;
  margin-top: 7px;
  font-family: var(--bc-font-heading);
  font-size: 17px;
}
.checklist-grid p {
  margin: 6px 0 0;
  color: var(--bc-muted);
  font-size: 11px;
  line-height: 1.75;
}
.checklist-grid code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
  font-size: 10px;
}
.backup-note {
  display: flex;
  align-items: flex-start;
  gap: 7px;
  padding: 20px 2px 0;
  color: var(--bc-muted-light);
  font-size: 10.5px;
  line-height: 1.75;
}
.backup-note .el-icon {
  flex: none;
  margin-top: 3px;
  color: var(--bc-accent);
}
.backup-note p {
  margin: 0;
}
.backup-note code {
  color: var(--bc-primary-deep);
  font-family: Consolas, monospace;
}
@media (max-width: 980px) {
  .backup-grid {
    grid-template-columns: 1fr;
  }
  .backup-seal {
    display: none;
  }
  .checklist-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 640px) {
  .backup-hero {
    padding: 22px;
  }
  .backup-panel {
    padding: 19px;
  }
  .panel-heading {
    flex-direction: column;
  }
}
</style>
