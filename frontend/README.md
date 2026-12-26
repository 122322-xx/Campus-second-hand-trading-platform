# 前端（Vue 3 + Vite）

> 状态：第 3 棒 C 已实现、已联调，`npm run build` 通过。
> 交接记录：[docs/handoff-3.md](../docs/handoff-3.md)
> 接棒条件：[四棒接力顺序表](../docs/project_order.md)；本地环境与 AI 测试方式：[environment.md](../docs/environment.md)。

## 已实现

- 登录 / 注册 / 个人资料；Bearer 会话、401 失效处理、角色守卫。
- 首页搜索与筛选：关键词、课程、分类、校区、成色、价格范围、排序、真实分页；筛选条件同步到 URL。
- 教材详情、收藏；预约使用一次生成的 `Idempotency-Key`，网络重试会复用。
- 发布教材、我的挂牌、携版本号的改价、上下架；版本冲突会提示刷新。
- 我的订单、订单详情、确认 / 完成 / 取消、评价和完整订单事件时间线。
- **S3 / S6 数据洞察页**：`v_course_price_stats` 课程成果均值、分类分布、近 24 个月订单与成交额、分页明细、`ROW_NUMBER()` 每门课最低三条；全部从真实 API 读取。
- **AI 估价页**：选择挂牌、展示建议区间、置信度、理由、样本依据、模型和留痕编号。
- **验收中心**：S1—S21 导航、数据库对象、索引筛选、订单事件与审计、CSV 导入、S21 并发演示、备份记录与真实备份/恢复按钮（D 接入）。
- 中文 UI、响应式布局、真实后端错误提示；不提供任意 SQL 输入，不把数据库异常堆栈直接显示给用户。

## 技术栈

- Vue 3 + Vite 8 + Vue Router 4
- Element Plus 与 `@element-plus/icons-vue`
- Axios
- ECharts 5
- 轻量本地 reactive auth store，无 Pinia

## 启动

要求 Node.js `>=22.12.0`（本机使用 22.24.0）。先按 [后端说明](../backend/README.md) 启动 FastAPI；数据库应已导入合成演示数据。

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

- 前端开发地址：<http://127.0.0.1:5173>
- API 地址：`.env.local` 中的 `VITE_API_BASE_URL`，默认 `http://127.0.0.1:8000`
- Windows PowerShell 如果执行策略阻止 `npm.ps1`，使用 `npm.cmd`。
- 生产构建：

```powershell
npm.cmd run build
```

- `.env.local` 只放浏览器可公开的 API 地址，不提交；禁止放 `VITE_LLM_API_KEY`、数据库密码等密钥。

## 页面入口

| 路径 | 页面 |
|---|---|
| `/` | 找教材 / 首页筛选 |
| `/insights` | S3 / S6 数据洞察 |
| `/listings/:id` | 教材详情、收藏、预约 |
| `/publish`、`/my-listings` | 发布与管理挂牌 |
| `/favorites` | 收藏 |
| `/orders`、`/orders/:id` | 订单列表、详情、评价 |
| `/ai` | AI 估价 |
| `/admin`（可用 `?tab=indexes` 等直接打开） | 验收中心 |
| `/profile` | 个人资料 |

验收中心的 tab：`overview`、`objects`、`indexes`、`events`、`import`、`concurrency`、`backup`。

## 演示账号

登录页的演示账号按钮会自动填入学号与统一演示密码。密码见 [data/README.md](../data/README.md)。

| 用途 | 学号 |
|---|---|
| 管理员（也是学生） | `2026000001` |
| 审计员（只读） | `2026000003` |
| 卖家 | `2026000004` |
| 买家甲 | `2026000005` |
| 买家乙 | `2026000006` |

审计员在合成数据里同时拥有 `AUDITOR,STUDENT` 两个角色，但后端 `Student` 写入依赖会拒绝任何 `AUDITOR`。前端按这一实际能力隐藏学生专属操作：审计员只看到验收中心与个人资料，手动访问学生页面也会被路由守卫拦下。

## AI 估价

前端默认调用 `POST /api/ai/price-advice`。AI 模式由后端 `.env` / 环境变量控制：

- `AI_MODE=mock`：规则估价，无需 key；页面同样显示“Mock 模式”。
- `AI_MODE=real`：后端调用 `LLM_API_BASE` 的 OpenAI 兼容接口；未填写 `LLM_API_KEY` 时会读取本机环境变量 `DEEPSEEK_API_KEY`。缺少必要配置会返回 503，而不是伪造结果。
- 网络、超时、HTTP 错误、JSON 解析或返回校验失败时，后端回退规则估价并在响应中带 `fallback=true`、`fallback_code` 与 `fallback_reason`。
- DeepSeek 成功时页面会明确显示“DeepSeek 在线模型”，并保留模型名、提示词版本和耗时；2026-12-26 已用 `deepseek-flash` / `price-v2` 完成真实联调。
- 建议价不会自动改挂牌；结果写入 `ai_advice`，展示留痕编号、提示词版本和耗时。

## 视图与验收证据

- 首页搜索读 `v_public_listing`；数据洞察读 `v_course_price_stats`，最低价榜单使用 `ROW_NUMBER()` 窗口排名。
- 验收中心的 S1—S21 卡片会跳转到对应 tab；由 A/B/D 负责、当前页只提供证据说明的验收点会弹出说明。
- 索引页明确区分 BTREE / HASH，并可按唯一、复合、HASH、book 表筛选；不把 InnoDB 索引宣称为真正的 HASH。
- 触发器清单可能为空，原因是应用账号没有触发器元数据权限；页面已提示，并让用户改看真实的订单事件与审计留痕。
- D 已接通备份页：`整库备份`（MYSQLDUMP）、`表级 SQL 导出`（SQL_EXPORT）与`恢复最近成功备份` 调用真实 `/api/admin/backup` 和 `/api/admin/backup/restore`，展示 `backup_record`、SHA-256 与 `RESTORE_DRILL` 审计；只读账号按钮禁用。证据见 [admin-backup.png](../docs/assets/admin-backup.png) 与 [phase5/ui_verification.md](../docs/evidence/phase5/ui_verification.md)。
- 界面截图见 [docs/assets](../docs/assets/)；手工走查与复现步骤见 [docs/handoff-3.md](../docs/handoff-3.md) 和 [docs/evidence/phase4](../docs/evidence/phase4/)。

## 验证

```powershell
cd frontend
npm.cmd run build

cd ..
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

C/D 合并后自测：`npm run build` 通过；后端 `12 passed`（原有 9 项 + D 备份恢复 1 项 + 新增 real provider 成功路径及 DeepSeek 环境变量配置 2 项）。浏览器走查覆盖登录、搜索筛选、发布、改价、收藏、预约、确认、完成、评价、AI 估价、S3/S6、验收中心、CSV 导入、S21 并发演示、审计员只读和异常路径，并在 `/ai` 页面完成 DeepSeek real 估价。

D 最终复跑：`npm run build` 通过；备份与恢复页三个按钮已解除占位并接入真实接口，浏览器实测 SQL 导出成功、恢复演练核对 1 表/900 行并刷新写入审计，截图见 [admin-backup.png](../docs/assets/admin-backup.png)，走查见 [phase5/ui_verification.md](../docs/evidence/phase5/ui_verification.md)。D 后续补充自动浏览器 smoke：[`scripts/e2e_smoke.mjs`](../scripts/e2e_smoke.mjs) 用 Node.js 22.24+ 内置 WebSocket 驱动本机 Chrome/Edge（无需 Playwright/Puppeteer），自动覆盖登录、首页、AI 估价（mock）与管理员备份页；合并后已修复浏览器自动探测并复跑 **11 checks passed**，证据见 [phase6/e2e_smoke.txt](../docs/evidence/phase6/e2e_smoke.txt) 与 [自动截图](../docs/evidence/phase6/e2e-admin-backup.png)。

## 已知限制

- D 已接入备份触发与恢复演练，前端只展示真实接口返回的 `backup_record`/`operation_audit` 与错误状态，不会假造成功。
- 图片字段接收 HTTP(S) 地址，不含二进制文件上传与对象存储。
- AI real 已完成 API + 浏览器的真实 DeepSeek 调用：D 的 [phase5 记录](../docs/evidence/phase5/ai_real_call.txt)（`price-v1`、advice #7/#8，[截图](../docs/assets/ai-price-advice-real.png)）与 C 的追加验证 [phase4 记录](../docs/evidence/phase4/ai-live-deepseek.md)（`price-v2`、advice #13/#20，[截图](../docs/assets/ai-price-advice-deepseek.png)）。real 模式优先 `LLM_API_KEY`，未填写时读取后端进程环境变量 `DEEPSEEK_API_KEY`；`AI_MODE=mock` 仍可离线兜底。密钥失效、限流、超时或返回无效时，后端回退规则并返回 `fallback=true` / `fallback_code`，页面不会伪装成真实模型成功；key 不进入前端或仓库。
- 应用账号枚举不到触发器时，验收中心只能显示空列表并引导查看事件/审计。
- 浏览器会话中的并发演示需要输入合成账号密码；该密码只存在于页面内存，不写入 localStorage 或日志。
