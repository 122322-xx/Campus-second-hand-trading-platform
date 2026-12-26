# 第 3 棒交接记录 · C 前端与现场演示

> 后续状态（D 最终收口）：本文件是 C 交付时的记录；“备份按钮禁用/待 D”已被 [handoff-4](handoff-4.md) 的正式 DCL、备份恢复 API、功能按钮和浏览器走查替代。D 复跑后端 10 passed、前端 build 成功。C 交付时 AI real 尚无真实 key；D 后续已用本机真实 DeepSeek 配置完成 API + 浏览器两次成功联调（`mode=real`、`fallback=false`，advice #7/#8），证据见 [phase5/ai_real_call.txt](evidence/phase5/ai_real_call.txt)，真实页面截图见 [ai-price-advice-real.png](assets/ai-price-advice-real.png)。

**2026-12-26** · 分支 `feat/frontend-C`，基于合并 A+B 后的 `main@d4d2aa1` · 对应 [项目顺序表](project_order.md) 第 3 棒和 [验收表](acceptance.md) S3、S6。

**D 接手前先复跑本文件的验证命令。** 系统现在可以在浏览器里从登录走到评价，管理员可以在验收中心按 S1—S21 找到入口，S21 并发实验可以直接从页面触发并清理。正式 DCL、备份恢复、报告和 PPT 仍待 D；验收中心的备份按钮目前是禁用占位，不伪造成功状态。

> **2026-12-26 追加更新（`feat/ai-deepseek-C`）**：AI real 模式已使用本机环境变量 `DEEPSEEK_API_KEY` 完成 DeepSeek 真实联调（`deepseek-flash`、提示词 `price-v2`）。补充了 `provider`、`fallback_code`、环境变量配置回退、提示词防注入和自动化测试；与 D 的备份测试合并后后端共 12 项测试通过。真实证据与截图见 [ai-live-deepseek.md](evidence/phase4/ai-live-deepseek.md) 和 [ai-price-advice-deepseek.png](assets/ai-price-advice-deepseek.png)。

## 本棒完成了什么

- Vue 3 + Vite 前端：路由、布局、认证守卫、Element Plus 与 ECharts；登录/注册、首页搜索筛选、教材详情、收藏、发布、我的挂牌、订单列表与详情、评价、个人资料。
- S3 / S6 数据洞察页：真实查询 `v_course_price_stats`、`v_public_listing` 与窗口排名；课程均价、分类分布、近 24 个月订单/成交额、课程成色明细和每门课最低三条。
- AI 估价页（`/ai`）并补齐 B 遗留的 `POST /api/ai/price-advice`：从 `v_ai_price_sample` 取样、mock/real 双模式、超时/解析/校验失败规则回退、结果写入 `ai_advice`、服务端校验建议价；追加 DeepSeek real 实调、`DEEPSEEK_API_KEY` 读取和安全的失败码。
- 管理员验收中心（`/admin`）：S1—S21 卡片入口、数据库对象、索引、事件与审计、CSV 导入、S21 并发演示、备份记录与占位按钮；所有数据走真实后端接口。
- 前端对角色做有效能力判断：审计员即使合成数据里同时带 `STUDENT`，也只显示只读验收与个人资料，学生页面由路由守卫拦下。
- 错误处理、幂等键复用、版本冲突提示、脱敏手机号、中文错误提示、响应式样式；没有任意 SQL 输入框。
- 新增浏览器走查记录、截图、AI 接口文档与自动化测试；验证并修复预约调错接口、小数输入原生校验、嵌套表单、审计员能力不一致等问题。

## 如何启动 / 运行

- 环境要求：Node.js `>=22.12.0`（验证用 22.24.0）、Python 3.12+（验证用 3.13.14）、MySQL 8（验证用 8.0.46）。后端环境准备和数据库初始化沿用 A/B 的 [handoff-1](handoff-1.md)、[handoff-2](handoff-2.md) 与 [backend/README.md](../backend/README.md)。
- C 未改表结构、约束或种子数据；数据库使用 A/B 已导入的 `bookcycle` 演示库。C 验证机为隔离的本机 MySQL `127.0.0.1:3307`，端口只是本地测试选择，不是代码要求。
- 后端配置在 `backend/.env`（不提交）：数据库连接、JWT/手机号密钥，以及 `AI_MODE`。默认 `AI_MODE=mock` 可直接演示；`real` 时优先读取 `LLM_API_KEY`，未填写或仍为占位符则读取后端进程环境变量 `DEEPSEEK_API_KEY`，未填的 `LLM_API_BASE` / `LLM_MODEL` 默认 `https://api.deepseek.com` / `deepseek-flash`。也支持显式填写这三项走其他 OpenAI 兼容接口；缺少真实模式必需配置会得到明确的 503 `CONFIG_ERROR`。
- 本次真实联调的本机配置：`AI_MODE=real`、`LLM_API_BASE=https://api.deepseek.com`、`LLM_MODEL=deepseek-flash`，`LLM_API_KEY` 保持占位符，由启动后端的进程读取本机用户环境变量 `DEEPSEEK_API_KEY`。`.env` 不提交，密钥没有写入仓库或文档。换一台机器时，确保启动后端的终端能继承 `DEEPSEEK_API_KEY`。
- 启动后端（仓库根目录）：

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

- 启动前端：

```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev
```

- 访问地址：前端 <http://127.0.0.1:5173>，后端 <http://127.0.0.1:8000>，Swagger <http://127.0.0.1:8000/docs>。`frontend/.env.local` 只需要公开的 `VITE_API_BASE_URL=http://127.0.0.1:8000`，不提交。
- 数据库重建/导入：本棒没有重跑完整空库导入。需要基线时按 [handoff-1](handoff-1.md) 的建库与 10 份 CSV 导入流程，再按 [handoff-2](handoff-2.md) 更新第 04 号过程脚本。C 的本地库因为真实走查包含额外演示订单、挂牌、改价和审计；截图中的计数是这一现场状态。

## 验证命令

```powershell
# 后端环境与 B 的验证命令
.\backend\.venv\Scripts\python.exe -m pip check
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
.\backend\.venv\Scripts\python.exe scripts\concurrency_claim.py
.\backend\.venv\Scripts\python.exe scripts\optimistic_lock_demo.py
.\backend\.venv\Scripts\python.exe scripts\isolation_demo.py

# 前端构建
cd frontend
npm.cmd run build
```

本次复跑结果：`pip check` 无损坏依赖；`pytest` 为 **12 passed**（含 C 追加的 real provider 成功路径、DeepSeek 环境变量配置测试，以及 D 的备份恢复集成测试）；`concurrency_claim.py` 通过（不同买家一成一败，同键重试同一订单）；`optimistic_lock_demo.py` 通过（同版本只有一个改价成功）；`isolation_demo.py` 通过（四类并发现象及 READ UNCOMMITTED 对照）；Q9 三项完整性检查均为 0；`npm run build` 成功。构建只有大于 500 kB 的 chunk 体积提示，不是错误。

## Demo 步骤

1. 启动 MySQL、FastAPI 和 Vite。打开 <http://127.0.0.1:5173>，登录页点击演示账号按钮会自动填学号和统一演示密码（密码见 [data/README.md](../data/README.md)）。
2. **买家主流程**：用 `2026000005` 登录 → 首页搜索/筛选 → 打开教材详情 → 收藏 → 预约。提交预约后页面跳到订单详情；重复网络重试复用同一幂等键。
3. **卖家主流程**：换 `2026000004` → 订单详情 → 确认预约 → 完成交易。再换回 `2026000005` 提交评分和评价；订单详情事件时间线包含创建、确认、完成三条事件。
4. **发布与改价**：买家或卖家进入 `/publish` 选择书目、成色、价格和校区发布；在 `/my-listings` 修改售价会携带版本号，若被其他页面改动会提示刷新。
5. **统计与 AI**：`/insights` 看课程成交均价、分类分布、月度趋势和两张真实表；`/ai` 选择挂牌生成建议，页面展示区间、理由、置信度、样本依据和留痕编号。本次 `real` 模式选中英语四六级（第3版）后，页面显示「DeepSeek 在线模型」、`deepseek-flash`、`price-v2`、10 条样本和建议价 ¥43.00。
6. **管理员验收**：用 `2026000001` 登录 `/admin`。验收导航可以跳转 S1—S21；查看数据库对象、索引筛选、事件/审计、CSV 导入、S21 并发实验，以及 D 已接入并可实测的备份页（见 [handoff-4](handoff-4.md)）。
7. **并发演示**：`/admin?tab=concurrency` 选择在售教材，填 `2026000005`、`2026000006` 和演示密码，点击「并发提交两笔预约」；应得到一成一败。点击「清理演示：取消成功订单」把挂牌恢复为在售。
8. **审计员只读**：用 `2026000003` 登录，看到「审计员 · 只读」；学生页面和写入操作被隐藏或拦截。

## 已通过测试

- 后端 12 项真实 HTTP + MySQL 测试通过（D 备份测试 + C 的 AI 追加用例），包含 AI mock 估价、`ai_advice` 留痕、real provider 成功路径、real provider 不可达时的规则回退，以及 `DEEPSEEK_API_KEY` 配置回退。
- B 的并发、乐观锁、隔离实验脚本复跑通过；验证后 Q9 三项数据完整性检查仍为 0。
- 前端生产构建通过（Vite 8.4.6）。
- 浏览器走查覆盖：首页搜索/筛选与 URL 同步、详情/收藏、预约→确认→完成→评价、发布、改价、订单与事件、AI 估价（含 DeepSeek real 成功）、S3/S6 图表与分页表、验收中心全部 tab、CSV 跳过导入、S21 并发与清理、审计员只读。

## 证据位置

- S3 / S6 页面：`/`、`/insights`；截图 [insights-overview.png](assets/insights-overview.png)、[insights-charts.png](assets/insights-charts.png)；详细走查 [evidence/phase4/ui-verification.md](evidence/phase4/ui-verification.md)。
- S2 导入页：`/admin?tab=import`；测试文件 [csv-skip-category.csv](evidence/phase4/csv-skip-category.csv)，结果为新增 0、跳过 1。
- S7 改价：`/my-listings`；S15/S16：`/admin?tab=objects`、`/admin?tab=events`；S21：`/admin?tab=concurrency`，截图 [admin-concurrency.png](assets/admin-concurrency.png)。
- AI 接口：`POST /api/ai/price-advice`，契约、响应字段、mock/real 与回退说明见 [api.md](api.md)；真实联调结果与证据见 [ai-live-deepseek.md](evidence/phase4/ai-live-deepseek.md)，页面截图 [ai-price-advice-deepseek.png](assets/ai-price-advice-deepseek.png)（mock 截图保留为 [ai-price-advice.png](assets/ai-price-advice.png)）。
- 其他截图：[首页](assets/home-browse.png)、[发布表单](assets/publish-form.png)、[订单详情](assets/order-detail-pending.png)、[验收总览](assets/admin-overview.png)。
- 代码证据：`frontend/src/`、`backend/app/ai.py`、`backend/app/config.py`、`backend/app/main.py`、`backend/tests/test_backend.py`；本次验证命令与输出汇总见 [verification.txt](evidence/phase4/verification.txt)，历史 B 证据见 [phase3/backend.txt](evidence/phase3/backend.txt)。

## 未解决问题

- S17—S20 仍由 D 负责：`backup_record` 当前为空，验收中心 `/admin?tab=backup` 的「触发备份」「恢复演练」禁用，等待 D 的 SQL/客户端备份恢复脚本与 `/api/admin/backup` 接口；不要把它当作已完成。
- AI real 模式已由 D 和 C 追加完成真实联调（D 的 [phase5 记录](evidence/phase5/ai_real_call.txt) 为 `price-v1`、#7/#8；C 的 `price-v2` 见 [phase4 记录](evidence/phase4/ai-live-deepseek.md)）。之后若密钥失效、限流、超时或返回格式异常，后端会回退规则并返回 `fallback=true` / `fallback_code`，不会冒充真实模型成功。其他 OpenAI 兼容接口的真实成功路径未逐一联调（通用成功路径由本地 stub 测试覆盖）。
- 应用连接 `cx_app` 枚举不到触发器元数据，`/admin?tab=objects` 可能显示 0 个触发器；页面已解释，S16 的实际效果用事件/审计复核。正式 DCL 由 D 补齐。
- 图片只支持填写 HTTP(S) 地址，不包含二进制上传与对象存储。
- C 交付时只有手工浏览器走查与后端 `pytest`；D 后续已补自动浏览器 smoke（`scripts/e2e_smoke.mjs`，真实 Chrome，11 checks passed，见 `evidence/phase6/`），但不覆盖 C 阶段全部手工分支。
- 本地测试库被真实演示写入（新增挂牌、完整订单和评价、并发实验后的已取消订单、收藏、AI 留痕、改价/导入审计、版本号递增）；需要干净基线时按 A 的导入链重建。

## 下一棒从哪里开始

- 接手前必须复跑：`pytest`、三个 B 脚本、Q9 三项检查和 `npm run build`；先用管理员 `2026000001` 走一遍 `/admin`。
- D 的优先任务：正式 DCL 账号与最小权限证据、`SELECT ... INTO OUTFILE`/影子表恢复、`mysqldump`/客户端工具恢复和定时任务，然后把 `/api/admin/backup` 与恢复状态接入验收中心的备份页并解除禁用。
- 需要先确认：D 的备份接口字段/触发方式；最终演示库是否以本机重新导入的种子为基线；现场演示 real 模式时需保留后端进程对 `DEEPSEEK_API_KEY` 的读取与网络可用性，同时保留 mock 兜底。
- 继续遵守交接规则：不要改 A/B 已定义的 16 张表结构；四个成员各自的本地库用同一套 `db/` 脚本重建。

## 交棒确认

- [x] 上一棒 B 的验证命令已在当前电脑复跑通过（`pip check`、`pytest`、三个并发/事务脚本、Q9）。
- [x] 交棒物可运行、可复查；前端 `npm run build` 通过，页面已接真实接口。
- [x] 已知问题已写明，没有用“口头说明”代替；S17—S20 不会伪造成完成。
- [x] `.env`、密钥和未脱敏个人信息未进入仓库；前端只提交 `.env.example`。
- [x] 交接已记录在 [README](../README.md)、[acceptance.md](acceptance.md)、[docs/README.md](README.md) 和本文件。
