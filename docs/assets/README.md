# 文档图片与证据资产

此目录保存 ER 导出图和后续的界面截图、索引查询结果、并发实验输出、备份恢复截图等文档资产。

## 当前已有文件

| 文件 | 说明 | 生成方式 |
|---|---|---|
| `er.png` | ER 图静态预览，可直接插入报告 | 由 [er.md](../er.md) 中的 Mermaid 源码经 Kroki 渲染 |
| `er.svg` | ER 图矢量版本，适合缩放后放入 PPT | 同上 |
| `home-browse.png` | 首页找教材、筛选入口与精选教材 | 2026-12-26 C 端浏览器走查 |
| `insights-overview.png` | S3/S6 数据洞察页顶部指标与查询说明 | 同上 |
| `insights-charts.png` | 课程成交均价、分类分布与月度趋势图 | 同上 |
| `ai-price-advice.png` | AI 估价页的建议区间、理由、置信度和样本 | 同上 |
| `ai-price-advice-real.png` | AI 估价页真实模型成功结果：真实模型标记、建议 ¥35.00/¥43.00/¥53.98、置信度 78%、留痕 #8、deepseek-flash | 2026-12-26 D 在 `AI_MODE=real` 真实后端上以演示买家 0005 点击生成后整页截图；证据见 [ai_real_call.txt](../evidence/phase5/ai_real_call.txt) |
| `ai-price-advice-real-hero.png` | 上述真实模型截图的投屏局部：保留“选择要估价的教材”与“估价结果”两个主面板（真实模型标记、区间、理由、样本依据、留痕 #8 均可见） | Pillow 裁切 `ai-price-advice-real.png` 的 `(330,275,1600,1000)`，用于答辩 PPT 第 12 页大图；原始整页截图不变 |
| `ai-price-advice-deepseek.png` | DeepSeek 真实模型返回的建议价、理由、置信度与 10 条样本；页面标注「DeepSeek 在线模型」、`deepseek-flash`、`price-v2` | 2026-12-26 C 追加真实联调 |
| `publish-form.png` | 教材发布表单与实时预览 | 同上 |
| `order-detail-pending.png` | 买家预约成功后的订单详情（待卖家确认） | 同上 |
| `admin-overview.png` | 验收中心总览与 S1—S21 入口页 | 同上 |
| `admin-concurrency.png` | S21 双买家并发预约结果与清理入口 | 同上 |
| `admin-backup.png` | D 的备份与恢复页：整库/SQL 导出/恢复按钮、最近备份、SHA-256、恢复演练记录 | 2026-12-26 D 在真实 FastAPI+Vite 上点击 SQL 导出与恢复演练后走查，见 [phase5/ui_verification.md](../evidence/phase5/ui_verification.md) |
| `admin-backup-hero.png` | 由 `admin-backup.png` 裁切的投屏大图：保留绿色“备份、恢复与演练”控制区（三按钮）、最近一次已完成备份（#10）、最近记录（#10、#9、#8、#7、#4） | Pillow 裁切完整截图的 `(0,350,1249,1010)`，用于答辩 PPT 第 15 页大图；原始整页截图不变 |
| `admin-backup-top.png` | 此前版本的顶部裁切版（历史资产，当前版式不再使用） | Pillow 裁切 `(0,0,1249,1010)`；保留作历史版本资产，不进入当前 PPT |

界面证据来自真实本地前后端，不计入 21 项验收点的完整证据；对应走查结果见 [phase4/ui-verification.md](../evidence/phase4/ui-verification.md) 与 [phase5/ui_verification.md](../evidence/phase5/ui_verification.md)。C 的部分截图顶部带有自动化浏览工具的浮层（“DeepSeek …”），它不是应用界面的一部分；D 的 `admin-backup.png` 为清理浮层后重拍。截图中的学号均为仓库与种子数据公开的合成演示账号，不含真实个人信息；演示账号、生成的订单、备份与计数说明统一写在走查记录里。

修改 `er.md` 的 Mermaid 源码后，应重新导出这两个文件，避免图文不一致。

## 约定

- 文件使用有意义的英文名，例如 `er-overview.png`、`claim-concurrency.jpg`、`index-hash.png`。
- 截图必须隐藏或打码手机号、学号、密码哈希、令牌、密钥和真实姓名。
- 每张证据图应在 [验收对照表](../acceptance.md) 或报告中注明来源、命令和日期。
- 不提交大量自动备份产物；必要的演示证据只保留脱敏后的关键截图。
