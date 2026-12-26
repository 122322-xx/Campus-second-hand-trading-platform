# 阶段四 C 端联调与浏览器走查

**日期：** 2026-12-26  
**环境：** Windows；MySQL 8.0.46（本机隔离演示库，端口 3307）；FastAPI `127.0.0.1:8000`；Vite `127.0.0.1:5173`；Node 22.24.0。  
**执行方式：** 真实 HTTP + 真实 MySQL；浏览器操作与真实页面渲染截图；未用前端假数据替代接口。

## 复跑命令

```powershell
# 根目录
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
# 结果：12 passed（合并 D 的最新交付后；C 首次走查时为 9 passed，DeepSeek 追加时为 11）

cd frontend
npm.cmd run build
# 结果：vite build 成功（有 >500 kB chunk 体积提示，不是错误）
```

后端 `pytest` 的用例覆盖：AI mock 估价、`ai_advice` 留痕、未登录/审计员/不存在挂牌的拒绝、real provider 不可达时 `mode=real, fallback=true` 的规则回退；追加用例覆盖 real provider 成功路径和 `DEEPSEEK_API_KEY` 配置回退。

## 浏览器走查结果

| 走查项 | 实际观察 |
|---|---|
| 角色登录 | 买家 `2026000005`、卖家 `2026000004`、管理员 `2026000001`、审计员 `2026000003` 均可登录；登录页演示账号按钮自动填学号和统一演示密码 |
| 首页筛选 | 以 `q=数据库&min_price=20.5&max_price=60.25&sort=price_asc` 访问，筛选项回填，页面显示 10 条并在点击「应用筛选」后同步 URL |
| 发布与手动校验 | 选择《数据库系统原理（第13版）》、成色「近全新」、原价 88.00、售价 42.50、校区东校区后发布成功；created listing_id 以现场为准 |
| 卖家改价 | 「我的挂牌」对话框成功将 listing #226 的售价从 36.98 改为 35.50（版本 #1 → #2），审计页出现 `¥36.98 → ¥35.50`；为恢复演示基线，又在同页改回 36.98（版本 #2 → #3），两条改价都有审计 |
| 收藏 | 教材详情按钮从「收藏」变为「已收藏」，收藏页出现该挂牌，重复收藏不新增关系 |
| 完整订单 | 买家 #5 预约挂牌 #160 → 卖家 #4 确认 → 卖家 #4 完成 → 买家 #5 评价 5.0；订单详情出现三条事件和评价。本地测试订单为 #732 |
| S3 / S6 | 数据洞察页显示指标卡、课程成交价图、分类分布图、月度订单/成交额图和两张明细表；三块 ECharts canvas 实际渲染，表格取真实分页数据 |
| AI 估价（首次 mock） | 对 listing #832 自动估价：10 条同分类同成色样本、建议区间 ¥34.71—¥53.98、建议价 ¥42.96、置信度 75%；页面显示留痕编号、mock 模式和统计依据 |
| AI 估价（追加 real） | 2026-12-26 使用本机 `DEEPSEEK_API_KEY` 调用 DeepSeek：页面显示「DeepSeek 在线模型」、`deepseek-flash`、`price-v2`，advice #13 建议价 ¥43.00、区间 ¥37.50—¥50.00、置信度 72%、2689 ms；后端返回 `provider=deepseek, fallback=false`。证据见 [ai-live-deepseek.md](ai-live-deepseek.md) |
| 合并后复验 | 种子基线重建后再次实测：API advice #33（建议 ¥42.50）、页面 advice #35（建议 ¥42.96）；合并后 `pytest` 12 passed、D 的自动 E2E smoke 11 checks passed（Node 22.24.0 + Edge 159）。详见 [verification.txt](verification.txt) 与 [ai-live-deepseek.md](ai-live-deepseek.md) |
| CSV 导入 | 管理员在分类页上传 [csv-skip-category.csv](csv-skip-category.csv)：现有 `category_id=1` 内容一致，结果为新增 0、跳过 1，审计记录已生成 |
| 验收中心 | 管理员可查看 21 项导航、数据库对象、索引筛选、事件与审计、CSV 导入、并发实验、备份与恢复；S1—S21 卡片跳转正确 |
| S21 并发 | 用买家 #5、#6 同时预约 listing #109：一次 HTTP 200、一次 409 `LISTING_NOT_AVAILABLE`；页面判定「一成一败：并发控制生效」；点击清理取消成功订单后挂牌恢复在售 |
| 备份占位 | `/admin?tab=backup` 能读取 `backup_record`（当前为空）并显示「待 D 接入备份接口」；不会伪造成功状态 |
| 审计员只读 | 审计员页头显示「审计员 · 只读」，释放预约按钮禁用；访问 `/orders` 被路由守卫拦下，回到首页并给出权限提示 |
| 个人资料 | 学生资料页显示脱敏手机号；保存昵称/校区成功，手机号留空时保持不变 |

## 本轮发现并修复的问题

1. **预约调用了错误接口**：教材详情的预约请求曾错误调用 `POST /listings`，导致 422；已改为 `POST /orders`，并保留一次预约复用同一幂等键的语义。
2. **小数输入被原生校验拦截**：`el-input-number` 默认 `step=1`，带两位小数的价格会阻止表单提交；首页筛选、发布和改价统一设置 `step=0.01`。
3. **嵌套原生表单**：我的挂牌改价弹窗内同时存在外层 `form` 和 `el-form`；移除外层 `form`，并为内层 `el-form` 增加提交保护。
4. **字段不存在**：挂牌列表接口没有 `updated_at`，我的挂牌卡片改用真实的 `created_at` 显示发布日期。
5. **审计员能力不一致**：合成审计员同时带 `STUDENT`，但 B 的 `Student` 依赖拒绝任何 `AUDITOR`；前端按有效能力隐藏学生入口并加路由守卫，后端语义保持不变。
6. **个人资料状态**：`/auth/me` 不返回内部 `status` 字段；页面不再展示空状态，而按成功登录的激活语义显示「正常（已激活）」。

## 本地测试数据说明

本机浏览器走查是真实写入，因此测试库不是纯净基线：存在新挂牌、完整订单 #732 及其评价、并发实验后保留的已取消订单、收藏、AI 留痕、改价和 CSV 导入审计，以及相关版本号增加。截图中的计数来自这一现场状态。需要基线时，按 [handoff-1](../../handoff-1.md) 的导入链重建演示库。

## 截图

截图位于 [docs/assets](../../assets/)，页面均为运行中的真实界面：

- [home-browse.png](../../assets/home-browse.png)
- [insights-overview.png](../../assets/insights-overview.png)
- [insights-charts.png](../../assets/insights-charts.png)
- [ai-price-advice.png](../../assets/ai-price-advice.png)（首次 mock 走查）
- [ai-price-advice-deepseek.png](../../assets/ai-price-advice-deepseek.png)（追加 DeepSeek real 联调）
- [publish-form.png](../../assets/publish-form.png)
- [order-detail-pending.png](../../assets/order-detail-pending.png)
- [admin-overview.png](../../assets/admin-overview.png)
- [admin-concurrency.png](../../assets/admin-concurrency.png)

个别截图顶部带有自动化浏览工具的浮层（“DeepSeek …”），它不是应用界面的一部分；页面内容均为真实运行结果。
