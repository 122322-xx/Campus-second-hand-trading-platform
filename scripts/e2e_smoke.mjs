#!/usr/bin/env node
/**
 * 书循环 · 无第三方依赖的浏览器 E2E smoke
 *
 * 使用 Node.js 24 自带的 fetch/WebSocket 和本机 Chrome 的 DevTools Protocol，
 * 不安装 Playwright/Puppeteer。脚本在需要时启动后端（AI_MODE=mock）与 Vite，
 * 以真实浏览器操作登录、首页数据、AI 估价和管理员备份页，结束后清理自己启动的进程。
 *
 * 用法：
 *   node scripts/e2e_smoke.mjs
 *   node scripts/e2e_smoke.mjs --output docs/evidence/phase6/e2e_smoke.txt
 */
import { spawn, spawnSync } from 'node:child_process';
import { access, mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises';
import { constants as fsConstants, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import process from 'node:process';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BACKEND = 'http://127.0.0.1:8000';
const FRONTEND = 'http://127.0.0.1:5173';
const IS_WIN = process.platform === 'win32';
const logLines = [];
const managed = [];
let chrome = null;
let profileDir = null;
let cdp = null;
let passed = 0;
let failed = false;

function log(text = '') {
  logLines.push(String(text));
  console.log(String(text));
}

function check(condition, name, detail = '') {
  if (!condition) {
    log(`[FAIL] ${name}${detail ? ' | ' + detail : ''}`);
    throw new Error(name + (detail ? ': ' + detail : ''));
  }
  passed += 1;
  log(`[PASS] ${name}${detail ? ' | ' + detail : ''}`);
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function exists(file) {
  try {
    await access(file, fsConstants.F_OK);
    return true;
  } catch {
    return false;
  }
}

function tail(text, size = 2500) {
  text = String(text || '');
  return text.length > size ? text.slice(-size) : text;
}

function startManaged(label, command, args, options = {}) {
  const child = spawn(command, args, {
    cwd: options.cwd,
    env: options.env,
    shell: Boolean(options.shell),
    windowsHide: true,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  const record = { label, child, output: '', exited: null };
  child.stdout?.on('data', (chunk) => {
    record.output = tail(record.output + chunk.toString(), 12000);
  });
  child.stderr?.on('data', (chunk) => {
    record.output = tail(record.output + chunk.toString(), 12000);
  });
  child.on('exit', (code, signal) => {
    record.exited = { code, signal };
  });
  managed.push(record);
  return record;
}

function stopManaged(record) {
  if (!record || record.exited || !record.child.pid) return;
  if (IS_WIN) {
    spawnSync('taskkill', ['/PID', String(record.child.pid), '/T', '/F'], {
      stdio: 'ignore',
      windowsHide: true,
    });
  } else {
    try {
      record.child.kill('SIGTERM');
    } catch {}
  }
}

async function waitHttp(url, timeoutMs, label, record) {
  const deadline = Date.now() + timeoutMs;
  let lastError = '';
  while (Date.now() < deadline) {
    if (record?.exited) {
      throw new Error(`${label} 提前退出：${JSON.stringify(record.exited)}\n${record.output}`);
    }
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(2000) });
      if (response.ok) return response;
      lastError = `HTTP ${response.status}`;
    } catch (error) {
      lastError = String(error.message || error);
    }
    await sleep(350);
  }
  throw new Error(`等待 ${label} 超时：${lastError}\n${record?.output || ''}`);
}

async function ensureServers() {
  let backendRecord = null;
  let backendReused = false;
  try {
    await waitHttp(`${BACKEND}/health`, 1500, '已有后端', null);
    backendReused = true;
  } catch {
    const python = process.env.BOOKCYCLE_PYTHON
      || path.join(ROOT, 'backend', '.venv', 'Scripts', 'python.exe');
    if (!(await exists(python))) throw new Error(`找不到后端 Python：${python}`);
    backendRecord = startManaged(
      'uvicorn',
      python,
      ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000'],
      {
        cwd: path.join(ROOT, 'backend'),
        // 覆盖 .env，让 E2E 稳定验证本地回退，不消耗真实模型调用额度。
        env: { ...process.env, AI_MODE: 'mock', PYTHONIOENCODING: 'utf-8' },
      },
    );
    await waitHttp(`${BACKEND}/health`, 30000, '后端 uvicorn', backendRecord);
    log('[INFO] 后端由脚本启动：AI_MODE=mock（仅覆盖本进程，不修改 backend/.env）');
  }
  if (backendReused) log('[INFO] 复用已运行的后端');

  let frontendRecord = null;
  let frontendReused = false;
  try {
    await waitHttp(`${FRONTEND}/`, 1500, '已有前端', null);
    frontendReused = true;
  } catch {
    if (IS_WIN) {
      const comspec = process.env.ComSpec || 'cmd.exe';
      frontendRecord = startManaged(
        'vite',
        comspec,
        ['/d', '/s', '/c', 'npm.cmd run dev -- --host 127.0.0.1 --port 5173'],
        { cwd: path.join(ROOT, 'frontend'), env: process.env },
      );
    } else {
      frontendRecord = startManaged(
        'vite',
        'npm',
        ['run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173'],
        { cwd: path.join(ROOT, 'frontend'), env: process.env },
      );
    }
    await waitHttp(`${FRONTEND}/`, 30000, '前端 Vite', frontendRecord);
    log('[INFO] 前端 Vite 由脚本启动');
  }
  if (frontendReused) log('[INFO] 复用已运行的前端');
}

class ChromeSession {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.nextId = 0;
    this.pending = new Map();
    this.ws = null;
  }

  async open() {
    await new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.wsUrl);
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', () => reject(new Error('CDP WebSocket 连接失败')), {
        once: true,
      });
    });
    this.ws.addEventListener('message', (event) => {
      let text = event.data;
      if (typeof text !== 'string') text = Buffer.from(text).toString('utf8');
      const message = JSON.parse(text);
      if (!message.id) return;
      const waiter = this.pending.get(message.id);
      if (!waiter) return;
      this.pending.delete(message.id);
      if (message.error) waiter.reject(new Error(JSON.stringify(message.error)));
      else waiter.resolve(message.result || {});
    });
  }

  send(method, params = {}) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return Promise.reject(new Error('CDP 未连接'));
    }
    const id = ++this.nextId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  async evaluate(expression) {
    const result = await this.send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true,
      userGesture: true,
    });
    if (result.exceptionDetails) {
      const detail = result.exceptionDetails.exception?.description
        || result.exceptionDetails.text
        || 'unknown';
      throw new Error(`页面脚本异常：${detail}`);
    }
    return result.result?.value;
  }

  async waitFor(expression, description, timeoutMs = 20000) {
    const deadline = Date.now() + timeoutMs;
    let last = null;
    while (Date.now() < deadline) {
      try {
        last = await this.evaluate(expression);
        if (last) return last;
      } catch (error) {
        last = String(error.message || error);
      }
      await sleep(220);
    }
    throw new Error(`等待页面条件超时：${description}；最后结果=${JSON.stringify(last)}`);
  }

  async navigate(url) {
    await this.send('Page.navigate', { url });
    await this.waitFor(
      "document.readyState === 'complete' && location.href.startsWith('http')",
      `加载 ${url}`,
    );
    await sleep(250);
  }

  close() {
    try {
      this.ws?.close();
    } catch {}
  }
}

function findChrome() {
  const candidates = [
    process.env.CHROME_PATH,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
  ].filter(Boolean);
  // The first configured path may not be installed; use any available Chromium
  // build (Chrome or Edge) on this machine.
  return candidates.find((candidate) => existsSync(candidate)) || null;
}

async function pageClickByText(selector, text) {
  const ok = await cdp.evaluate(`(() => {
    const nodes = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const node = nodes.find((n) => (n.innerText || n.textContent || '').includes(${JSON.stringify(text)}));
    if (!node) return false;
    node.click();
    return true;
  })()`);
  if (!ok) throw new Error(`找不到可点击元素 ${selector} 文本包含 ${text}`);
}

async function loginWithDemo(label) {
  await cdp.waitFor("!!document.querySelector('button.auth-submit') && document.querySelectorAll('.demo-accounts button').length >= 2", '登录表单');
  await pageClickByText('.demo-accounts button', label);
  await sleep(150);
  const filled = await cdp.evaluate(`(() => {
    const input = document.querySelector('input[autocomplete="username"]');
    const pwd = document.querySelector('input[type="password"]');
    return Boolean(input && input.value && pwd && pwd.value);
  })()`);
  if (!filled) throw new Error(`点击 ${label} 后登录表单未填充`);
  await cdp.evaluate("document.querySelector('button.auth-submit').click()");
  await cdp.waitFor("location.pathname !== '/login' && localStorage.length > 0", `${label} 登录完成`);
  await sleep(300);
}

async function main() {
  const args = process.argv.slice(2);
  let outputPath = null;
  const outIndex = args.indexOf('--output');
  if (outIndex >= 0) outputPath = path.resolve(args[outIndex + 1] || '');

  log('# BookCycle automated browser E2E smoke');
  log(`# 时间: ${new Date().toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })}`);
  log(`# 运行环境: Windows=${IS_WIN}; Node=${process.version}; Chrome via DevTools Protocol`);
  log('# 依赖: 仅 Node 内置 fetch/WebSocket + 本机 Chrome；无 Playwright/Puppeteer 安装');
  log('');

  await ensureServers();

  const chromePath = findChrome();
  if (!chromePath || !(await exists(chromePath))) throw new Error('找不到 Chrome/Edge 可执行文件');
  const debugPort = 9400 + Math.floor(Math.random() * 400);
  profileDir = await mkdtemp(path.join(tmpdir(), 'bookcycle-e2e-'));
  chrome = startManaged('chrome', chromePath, [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-background-networking',
    '--remote-allow-origins=*',
    `--remote-debugging-port=${debugPort}`,
    `--user-data-dir=${profileDir}`,
    '--window-size=1440,1000',
    'about:blank',
  ]);
  const versionResponse = await waitHttp(`http://127.0.0.1:${debugPort}/json/version`, 20000, 'Chrome DevTools', chrome);
  const version = await versionResponse.json();
  log(`[INFO] 浏览器: ${version.Browser}`);
  const targetResponse = await fetch(
    `http://127.0.0.1:${debugPort}/json/new?${encodeURIComponent('about:blank')}`,
    { method: 'PUT' },
  );
  const target = await targetResponse.json();
  cdp = new ChromeSession(target.webSocketDebuggerUrl);
  await cdp.open();
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Page.addScriptToEvaluateOnNewDocument', {
    source: [
      'window.__e2eErrors = [];',
      "window.addEventListener('error', (e) => window.__e2eErrors.push(String(e.message || e.error || 'error')));",
      "window.addEventListener('unhandledrejection', (e) => window.__e2eErrors.push(String(e.reason || 'unhandledrejection')));",
    ].join('\n'),
  });

  // 1) 买家真实登录 + 首页取到数据库里的挂牌
  await cdp.navigate(`${FRONTEND}/login`);
  check((await cdp.evaluate('document.title')).includes('登录'), '打开登录页');
  await loginWithDemo('买家 0005');
  check((await cdp.evaluate('location.pathname')) === '/', '买家登录并跳转首页');
  await cdp.waitFor("document.body.innerText.includes('英语四六级')", '首页挂牌由 API 渲染');
  check(true, '首页显示数据库挂牌', '英语四六级（来自真实 listing API）');

  // 2) AI 估价：选择默认在售教材 -> 生成建议 -> 结果卡与留痕
  await cdp.navigate(`${FRONTEND}/ai`);
  await cdp.waitFor(
    "!!document.querySelector('button.estimate-button') && !document.querySelector('button.estimate-button').disabled",
    'AI 页选中教材并可估价',
  );
  check((await cdp.evaluate('document.title')).includes('AI 估价'), '打开 AI 估价页');
  await cdp.evaluate("document.querySelector('button.estimate-button').click()");
  await cdp.waitFor("!!document.querySelector('.result-mode') && document.querySelector('.result-panel').innerText.includes('留痕 #')", 'AI 结果渲染');
  const ai = await cdp.evaluate(`(() => {
    const text = document.querySelector('.result-panel').innerText;
    const match = text.match(/留痕\\s*#(\\d+)/);
    return {
      mode: document.querySelector('.result-mode').innerText.trim(),
      adviceId: match ? Number(match[1]) : null,
      hasSuggested: text.includes('建议售价'),
      hasReason: text.includes('同分类') || text.includes('置信度'),
      note: text.replace(/\\s+/g, ' ').slice(0, 180),
    };
  })()`);
  check(Boolean(ai.adviceId), 'AI 生成建议并写入 ai_advice', `advice_id=${ai.adviceId}；mode=${ai.mode}`);
  check(ai.hasSuggested && ai.hasReason, 'AI 结果卡显示售价、置信度/理由');
  check(ai.mode.includes('Mock') || ai.mode.includes('真实模型'), 'AI 结果模式有明确标识', ai.note);

  // 3) 切换管理员：清浏览器令牌后重新走 UI 登录，打开备份页核对按钮与记录
  await cdp.evaluate('localStorage.clear(); sessionStorage.clear()');
  await cdp.navigate(`${FRONTEND}/login`);
  await loginWithDemo('管理员 0001');
  await cdp.navigate(`${FRONTEND}/admin?tab=backup`);
  await cdp.waitFor(
    "document.body.innerText.includes('备份、恢复与演练') && [...document.querySelectorAll('button')].filter(b => ['整库备份','表级 SQL 导出','恢复最近成功备份'].some(x => b.innerText.includes(x))).length >= 3",
    '管理员备份页加载',
  );
  await sleep(500);
  const admin = await cdp.evaluate(`(() => {
    const buttons = [...document.querySelectorAll('button')]
      .filter((b) => ['整库备份','表级 SQL 导出','恢复最近成功备份'].some((x) => b.innerText.includes(x)))
      .map((b) => ({ label: b.innerText.replace(/\\s+/g, ' ').trim(), disabled: b.disabled }));
    const text = document.body.innerText;
    return {
      buttons,
      hasBackupRecord: text.includes('backup_record'),
      hasRecentRecords: text.includes('备份记录'),
      hasRestoreDrill: text.includes('恢复演练记录'),
      hasLatestStatus: text.includes('最近一次备份状态'),
      auditVisible: text.includes('operation_audit'),
    };
  })()`);
  check(admin.buttons.length === 3 && admin.buttons.every((b) => !b.disabled), '管理员备份页三个按钮全部可用', admin.buttons.map((b) => b.label).join(' / '));
  check(admin.hasBackupRecord && admin.hasRecentRecords && admin.hasLatestStatus, '备份页显示真实 backup_record 状态与记录');
  check(admin.hasRestoreDrill || admin.auditVisible, '备份页显示恢复演练/审计入口', `restore=${admin.hasRestoreDrill}, audit=${admin.auditVisible}`);

  // 4) 页面错误监听应为空；保存自动化真实截图
  const errors = await cdp.evaluate('window.__e2eErrors || []');
  check(Array.isArray(errors) && errors.length === 0, '页面无未捕获脚本错误', JSON.stringify(errors));
  const shot = await cdp.send('Page.captureScreenshot', { format: 'png', fromSurface: true });
  const evidenceDir = path.join(ROOT, 'docs', 'evidence', 'phase6');
  await mkdir(evidenceDir, { recursive: true });
  const shotPath = path.join(evidenceDir, 'e2e-admin-backup.png');
  await writeFile(shotPath, Buffer.from(shot.data, 'base64'));
  log(`[INFO] 自动截图: ${path.relative(ROOT, shotPath)}`);
  log(`[INFO] AI 测试留痕: ai_advice #${ai.adviceId}（本次 E2E 启动的后端覆盖 AI_MODE=mock，不改 .env）`);
  log('');
  log(`RESULT: ${passed} checks passed; failed=0`);
  if (outputPath) {
    await mkdir(path.dirname(outputPath), { recursive: true });
    await writeFile(outputPath, logLines.join('\n') + '\n', 'utf8');
  }
}

try {
  await main();
} catch (error) {
  failed = true;
  log(`[ERROR] ${error?.stack || error}`);
  log(`RESULT: FAILED after ${passed} passed checks`);
  const outputArg = process.argv.indexOf('--output');
  if (outputArg >= 0 && process.argv[outputArg + 1]) {
    const outputPath = path.resolve(process.argv[outputArg + 1]);
    try {
      await mkdir(path.dirname(outputPath), { recursive: true });
      await writeFile(outputPath, logLines.join('\n') + '\n', 'utf8');
    } catch {}
  }
} finally {
  // Chrome 的主进程可能是启动器的子进程；先通过 CDP 正常关浏览器，防止留下 headless 进程。
  try {
    if (cdp?.ws?.readyState === WebSocket.OPEN) {
      await Promise.race([cdp.send('Browser.close'), sleep(1500)]);
    }
  } catch {}
  try {
    cdp?.close();
  } catch {}
  await sleep(500);
  for (const record of [...managed].reverse()) stopManaged(record);
  await sleep(1500);
  try {
    if (profileDir) {
      await rm(profileDir, { recursive: true, force: true, maxRetries: 8, retryDelay: 250 });
    }
  } catch {}
  // 子进程管道在 Windows 上偶尔会延迟释放；所有断言/证据已写完，明确退出。
  process.exit(failed ? 1 : 0);
}
