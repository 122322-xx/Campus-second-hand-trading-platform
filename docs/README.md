# 设计文档索引

> 状态说明：这些文档同时包含设计基线、实现说明与证据；当前实现进度见仓库根目录的 [README](../README.md)，最终交付说明见 [handoff-4.md](handoff-4.md) 与 [report.md](report.md)。

## 当前执行基准

- 推进方式：**A → B → C → D 四棒接力**，不按固定周数排。
- 执行顺序和踩分点主责以 [project_order.md](project_order.md) 为准；每棒结束生成 `handoff-X.md`。
- 每台电脑本地 MySQL 数据库名为 `bookcycle`；共享联调库和最终演示环境见 [environment.md](environment.md)。
- 数据库地基、后端主流程、Vue 3 前端和 D 的安全/备份恢复均已通过本机验证。[B](handoff-2.md)、[C](handoff-3.md)、[D](handoff-4.md) 的交接说明列出验证命令、演示账号、证据、已知限制。

## 建议阅读顺序

> 没学过数据库、想先知道怎么把系统跑起来、怎么用 SQL 增删改查：先读 [启动、调库与增删改查入门](database-crud-guide.md)。它按“三层关系 → 启动系统 → MySQL 命令行 → 项目代码”的顺序讲，适合和下面的设计文档配合看。
>
> 准备答辩或现场演示：看 [答辩演示与数据库操作速查](defense-demo-guide.md)，其中按“本次实际操作复盘 → 增删改查 → 主键/外键/索引 → 视图/过程/触发器 → 并发、加密、防注入 → 特色功能 → 演示顺序”组织。

1. [项目方案 v1.0](project_plan_v1.md)：了解题目、范围、技术选型和风险；第 5 章的岗位方向作为角色背景，执行细节以顺序表为准。
2. [项目接力顺序表](project_order.md)：了解 A→B→C→D 每棒的交棒条件、交付物和踩分点主责。
3. [本地 MySQL 与 AI 密钥环境说明](environment.md)：了解本地、共享、最终演示三种环境和 `.env` 规则。
4. [需求规格说明](requirements.md)：明确用户角色、业务流程、功能边界和业务规则。
5. [概念结构设计（ER 图）](er.md)：查看实体、联系、基数和核心约束。
6. [数据字典](data_dictionary.md)：核对表、字段、主外键、索引及数据库对象。
7. [四人分工](division.md)：确认四棒角色、复核关系和协作约定。
8. [S1—S21 验收对照](acceptance.md)：查看每个踩分点的计划证据与责任角色。
9. [第 3 棒交接](handoff-3.md)：C 的前端、AI、验收中心、demo 步骤和证据位置。
10. [第 4 棒交接](handoff-4.md)：D 的 DCL、备份恢复、定时任务、接口/页面与最终检查。
11. [最终报告](report.md) 与 [安全矩阵](security_matrix.md)：答辩统稿与权限证据。
12. [交棒记录模板](handoff-template.md)：每棒结束时按统一格式留下交棒说明。

## 文档清单

| 文件 | 内容 | 维护角色 |
|---|---|---|
| [project_plan_v1.md](project_plan_v1.md) | 更新后的四人组方案；已同步四棒接力、环境路径和链接 | 全组 |
| [project_order.md](project_order.md) | 四棒执行顺序、交棒物、每棒检查和踩分点主责 | 全组，当前棒次执行人更新 |
| [environment.md](environment.md) | 本地/共享/最终环境、`.env` 结构、AI 模式与密钥规则 | B 维护技术细节，D 检查提交安全 |
| [requirements.md](requirements.md) | 背景、角色、功能、规则、非功能需求和范围边界 | D 统稿，全组评审 |
| [er.md](er.md) | Mermaid ER 图、联系说明和删除策略 | A 主责 |
| [data_dictionary.md](data_dictionary.md) | 16 张表的完整字段设计和数据库对象规划 | A 主责，B/C/D 复核 |
| [division.md](division.md) | 四棒职责、复核矩阵、交接规则和 Git 约定 | 全组 |
| [acceptance.md](acceptance.md) | 21 个踩分点的证据、责任人和状态 | D 汇总，全组更新 |
| [handoff-template.md](handoff-template.md) | 第 1—4 棒交棒记录的统一模板 | 每棒执行人填写 |
| [verification.md](verification.md) | 阶段二 SQL 层的导入、视图、索引、完整性、过程/触发器验证记录 | A 提供，D 复核 |
| [handoff-1.md](handoff-1.md) | 第 1 棒 A 的交棒说明、复跑命令与依赖 | A 主责 |
| [handoff-2.md](handoff-2.md) | 第 2 棒 B 的启动、测试、并发证据及遗留问题 | B 主责 |
| [handoff-3.md](handoff-3.md) | 第 3 棒 C 的前端启动、demo 步骤、走查结果和已知问题 | C 主责 |
| [handoff-4.md](handoff-4.md) | 第 4 棒 D 的 DCL、备份恢复、定时任务、验证结果、限制与最终检查 | D 主责 |
| [report.md](report.md) | 课程最终报告：背景、架构、数据库设计、流程、DAC、备份恢复、测试、分工与限制 | D 统稿 |
| [security_matrix.md](security_matrix.md) | 长期数据库账号的授权/拒绝矩阵、授权链实测与 RBAC 分层 | D 主责 |
| [api.md](api.md) | HTTP 接口、演示流程、AI 估价接口与错误处理 | B 提供，C 联调并补 AI 接口 |
| [database-crud-guide.md](database-crud-guide.md) | 零基础入门：三个窗口启动、MySQL 命令行、SQL 增删改查、项目 DB 封装、常见错误 | C 整理 |
| [defense-demo-guide.md](defense-demo-guide.md) | 答辩速查：本次联调复盘、CRUD 前后端映射、主键/外键/索引、视图/过程/触发器、并发控制、加密、防注入和演示顺序 | C 整理 |
| [preflight.md](preflight.md) | 阶段一 D 的环境、临时库四项预检与数据生成验证 | D 主责 |
| [evidence/phase4/](evidence/phase4/) | C 端浏览器走查、修复记录和导入测试 CSV | C 主责 |
| [evidence/phase5/](evidence/phase5/) | D 的 DCL、SQL/客户端备份恢复、mysqlimport、Workbench 自带客户端、定时任务、备份页走查与真实 AI 联调（advice #7/#8） | D 主责 |
| [evidence/phase6/](evidence/phase6/) | 后续加固：无第三方依赖的 Chrome CDP 自动化 E2E（11 checks passed，含自动截图）；Workbench GUI 授权超时尝试记录 | D 主责 |
| `assets/` | ER 图片、C 端界面截图和验收截图 | 各模块负责人 |

## 维护约定

- 执行主责、交接顺序和每棒交付物以 [project_order.md](project_order.md) 为准；若其他章节角色表述与其不一致，以顺序表为准并记录差异。
- 设计文档中的表结构必须与 `db/` 脚本一致；修改任一方时同步更新另一方。
- 数据库名统一为 `bookcycle`，环境变量名与 [environment.md](environment.md) 保持一致。
- 验收状态只有拿到可复查的证据后才能从“待实现”改为“已验收”。
- 涉及个人信息的截图必须打码，禁止把真实手机号、学号、密码或密钥写入文档。
- 更新关键决策时，在提交信息中说明影响范围，不要悄悄删除历史决策。
