# 书循环 —— 校园二手教材预约与循环平台

> 数据库系统综合实验大作业 · 四人组项目仓库 · A 吴小龙 / B 孙明杰 / C 袁毅 / D 颜福洪
> 项目定位：线上预约 + 线下见面的校园二手教材流转平台，不接真实支付。

## 当前状态

A 的数据库、B 的 FastAPI 后端和 C 的 Vue 3 前端已在本机联调；第 4 棒 D 已补齐正式 DCL、SQL/客户端备份恢复、Windows 定时任务、管理员备份按钮、测试证据、报告与答辩 PPT。最终交接见 [handoff-4](docs/handoff-4.md)、[报告](docs/report.md)；启动前端请看 [frontend/README.md](frontend/README.md)。

- [x] 仓库目录结构
- [x] 需求规格说明
- [x] 概念结构设计（Mermaid ER 图）
- [x] 逻辑数据字典（16 张表）
- [x] 四人分工与协作约定
- [x] S1—S21 验收点对照
- [x] [四棒接力顺序表](docs/project_order.md)
- [x] [本地 MySQL 与 AI 密钥环境说明](docs/environment.md)
- [x] [交棒记录模板](docs/handoff-template.md)
- [x] 后端/前端环境变量示例（`backend/.env.example`、`frontend/.env.example`）
- [x] 阶段一：`scripts/check_env.ps1`、`scripts/generate_demo_data.py`、10 个种子 CSV、预检与验证证据（[预检记录](docs/preflight.md)）
- [x] 第 1 棒 A：建库、约束、索引、视图、种子数据、基础查询、交棒记录（[阶段二验证](docs/verification.md)、[handoff-1](docs/handoff-1.md)）
- [x] B 的认证、挂牌、订单、评价、手机号保护、管理员导入、统计和并发实验已通过本机测试
- [x] 第 3 棒 C：Vue 3 前端主流程、S3/S6 查询与统计页、AI 估价页、验收中心、并发演示和 CSV 导入
- [x] AI 估价的 `/api/ai/price-advice` 接口已补齐（mock/real、规则回退、`ai_advice` 留痕）；2026-12-26 使用本机 `DEEPSEEK_API_KEY` 完成 DeepSeek 真实联调（`deepseek-flash`、`price-v2`）
- [x] 第 4 棒 D：DCL、SQL/客户端备份恢复、定时任务、测试证据、报告与 PPT
- [x] 报告、PPT 与答辩材料
- [x] 自动浏览器 E2E smoke：无第三方依赖，真实 Chrome/Edge 走查登录、首页、AI mock 与管理员备份页，11 项检查全部通过（[phase6 证据](docs/evidence/phase6/)）

> S2、S15、S16、S21 的后端证据见 [阶段三输出](docs/evidence/phase3/)；C 的页面证据、界面截图与走查记录见 [第 3 棒交接](docs/handoff-3.md) 和 [阶段四证据](docs/evidence/phase4/)。S17—S20 的 DAC、SQL/客户端备份恢复、定时任务、管理员界面与最终材料见 [阶段五证据](docs/evidence/phase5/)、[D 交接](docs/handoff-4.md)。网页自动化见 [阶段六证据](docs/evidence/phase6/)：`scripts/e2e_smoke.mjs` 的 Chrome CDP E2E smoke 共 **11 checks passed**。

## 四棒接力

不按固定周数排，按 **A → B → C → D** 顺序交接。上一棒必须让交付物可运行、写好 `docs/handoff-x.md`，下一棒接手后先复跑上一棒的验证命令。

| 棒次 | 执行人 | 核心工作 | 踩分点主责 |
|---|---|---|---|
| 第 1 棒 | 吴小龙（A） | 需求、ER、数据字典、建表、约束、索引、视图、种子数据、基础查询 | S1、S2、S4、S5、S7、S8—S14 |
| 第 2 棒 | 孙明杰（B） | 后端、认证、挂牌与订单、存储过程、触发器、事务、幂等、并发、AI 接口、密码哈希与手机号加密 | S15、S16、S21 |
| 第 3 棒 | 袁毅（C） | 前端主流程、视图查询页、统计页、AI 页面、验收中心、备份按钮、现场 demo | S3、S6 |
| 第 4 棒 | 颜福洪（D） | DAC、SQL 备份、客户端备份、恢复演练、测试证据、报告、PPT、最终收尾 | S17—S20 |

详细交棒条件、每棒顺序和检查清单见 [四棒接力顺序表](docs/project_order.md)。执行顺序和验收点主责以该表为准。

## 项目简介

学生可以发布、搜索、预约和评价二手教材。同一本教材同一时间只能有一个有效预约；交易以“线上预约 + 线下见面确认”为主。管理员负责数据导入、权限演示、备份恢复和实验验收。

核心约束：

- 一条挂牌同一时刻最多只有一个有效订单，由事务、行锁和数据库唯一约束三层保证。
- 密码只保存 Argon2id 哈希；手机号保存 AES-256-GCM 密文、HMAC 查重指纹和尾号，不保存明文。
- 挂牌改价使用版本号乐观锁，敏感操作写入审计表。
- AI 估价只读取聚合后的样本和书目信息，输出经服务端校验后留痕，不直接写业务数据。
- 课件写每 5 人一组，本方案按四人组编排，提交前需向任课教师确认人数要求。

## 范围与优先级

| 优先级 | 内容 |
|---|---|
| P0 | S1—S21 全部踩分点、发布/搜索/预约/完成/评价主流程、数据导入、备份恢复、报告 |
| P1 | AI 估价、密码哈希、手机号加密、管理员验收中心、统计图表 |
| P2 | 自然语言找书、图片上传增强、消息通知、更多推荐 |

时间紧张时先延后 P2 和视觉效果，不删减 S1—S21 对应的功能。

## 运行环境

- 每位成员本地安装 MySQL 8.0.35，数据库名统一为 `bookcycle`，字符集 `utf8mb4`；表结构通过 Git 中的 `db/` 脚本同步。
- 当前各成员使用各自的本机数据库联调。最终答辩可用一台电脑同时运行 MySQL、FastAPI 和构建后的前端。
- 后端配置放在本机 `backend/.env`，从 [backend/.env.example](backend/.env.example) 复制；该文件已被 Git 忽略。
- 前端只提交公开示例 [frontend/.env.example](frontend/.env.example)，真实配置放本机 `frontend/.env.local`，其中只能出现 API 地址等可公开信息。
- AI 估价默认 `AI_MODE=mock`；`real` 模式下优先读取 `LLM_API_KEY`，未填写时读取本机环境变量 `DEEPSEEK_API_KEY`，并默认使用 `https://api.deepseek.com`、`deepseek-flash`。也可显式配置其他 OpenAI 兼容接口。密钥只留在后端本机配置/环境，前端不接触 key；真实联调见 [DeepSeek 验证记录](docs/evidence/phase4/ai-live-deepseek.md)。
- 仓库不提交任何真实 `.env`、数据库密码、AI key、备份导出文件或含个人信息的截图。

完整说明见 [本地 MySQL 与 AI 密钥环境说明](docs/environment.md)。

## 仓库结构

```text
.
├── backend/                 FastAPI 业务接口与集成测试
│   ├── .env.example         后端环境变量示例（可提交）
│   └── .env                 本机真实配置（不提交）
├── frontend/                Vue 3 + Vite 前端（已实现，npm run build 通过）
│   └── .env.example         前端公开配置示例
├── db/                      01—09：建表、索引、视图、过程、触发器、DCL、种子/查询、SQL 备份恢复
├── data/                    D 生成的 10 个 CSV、manifest 与数据说明；已导入验证
├── scripts/                 环境预检、数据生成/导入、并发/事务实验、DCL、备份恢复、定时任务
├── docs/                    设计文档、验收对照、阶段一至五证据、handoff-1/2/3/4、最终报告
├── ppt/                     15 分钟中文答辩 PPT
├── .gitignore
└── README.md
```

## 文档导航

| 文档 | 内容 |
|---|---|
| [项目方案 v1.0](docs/project_plan_v1.md) | 更新后的四人组方案：四棒接力、技术选型、风险控制与交付要求 |
| [四棒接力顺序表](docs/project_order.md) | A→B→C→D 每棒顺序、交棒物、必须做到的条件和踩分点主责 |
| [本地 MySQL 与 AI 密钥环境说明](docs/environment.md) | 每人本地库、共享联调库、最终演示环境、`.env` 和 AI key 使用规则 |
| [需求规格说明](docs/requirements.md) | 背景、角色、功能需求、业务规则、非功能需求和范围边界 |
| [概念结构设计（ER 图）](docs/er.md) | 16 个实体、联系、基数与关键约束，附静态 ER 图 |
| [数据字典](docs/data_dictionary.md) | 表、字段、类型、主外键、索引、视图、存储过程与触发器设计 |
| [四人分工](docs/division.md) | 四棒角色、交付物、复核矩阵、交接规则和 Git 协作约定 |
| [S1—S21 验收对照](docs/acceptance.md) | 每个踩分点的计划证据、责任角色和当前状态 |
| [启动、调库与增删改查入门](docs/database-crud-guide.md) | 面向没学过数据库的同学：启动 MySQL/后端/前端、MySQL 命令行、SQL 增删改查、项目 DB 封装和常见报错 |
| [答辩演示与数据库操作速查](docs/defense-demo-guide.md) | 答辩用：本次联调复盘、前后端 CRUD 映射、主键/外键/索引、视图/过程/触发器、并发、加密、防注入和演示顺序 |
| [第 2 棒交接](docs/handoff-2.md) | B 的后端、并发、测试账号和接口联调说明 |
| [第 3 棒交接](docs/handoff-3.md) | C 的前端、AI 页面、验收中心、demo 步骤、截图位置与已知问题 |
| [第 4 棒交接](docs/handoff-4.md) | D 的 DCL、SQL/客户端备份恢复、定时任务、接口/页面、自测结果、已知限制与最终检查 |
| [最终报告](docs/report.md) | 背景、架构、数据库设计、数据准备、业务流程、DAC、备份恢复、测试与四人分工 |
| [自主存取控制矩阵](docs/security_matrix.md) | 四个数据库账号、允许/拒绝、WITH GRANT OPTION 与 REVOKE 证据 |
| [交棒记录模板](docs/handoff-template.md) | 每棒结束时填写启动方式、验证命令、已通过测试和遗留问题 |
| [文档索引](docs/README.md) | 按阅读顺序整理全部设计文档 |

## 技术栈

| 层级 | 选型 |
|---|---|
| 数据库 | MySQL 8.0.35、InnoDB、utf8mb4；数据库名 `bookcycle`；热词缓存表使用 MEMORY + HASH 索引 |
| 后端 | Python 3.12、FastAPI、Uvicorn、mysql-connector-python、Pydantic |
| 前端 | Vue 3、Vite、Element Plus、Axios、ECharts |
| 安全 | Argon2id、AES-256-GCM、HMAC-SHA256、RBAC |
| AI | 兼容 OpenAI 的接口；`AI_MODE=mock/real`；密钥只通过后端环境变量配置 |
| 数据与运维 | CSV 导入、`LOAD DATA`、`SELECT ... INTO OUTFILE`、`mysqldump`、`mysql`、`mysqlimport`、MySQL Workbench 自带客户端、Windows 任务计划程序 |
| 测试 | pytest、httpx；并发与异常实验使用双数据库连接脚本 |

## 数据库对象一览

- **13 张业务与权限表**：`student_user`、`sys_role`、`user_role`、`category`、`course`、`book`、`listing`、`listing_photo`、`favorite`、`trade_order`、`order_event`、`review`、`ai_advice`
- **3 张支撑表**：`operation_audit`、`backup_record`、`hot_keyword_cache`
- 已实现 4 个视图（含供 AI 使用的只读样本视图）、3 个存储过程、4 个触发器；具体设计见 [数据字典](docs/data_dictionary.md) 与 [验证记录](docs/verification.md)。

## 四人分工

| 角色 | 负责方向 |
|---|---|
| A | 数据库地基：需求梳理、ER、数据字典、建表/约束/索引/视图、种子数据、基础查询（S1、S2、S4、S5、S7、S8—S14） |
| B | 后端与数据库特性：FastAPI、认证、挂牌与订单、存储过程、触发器、并发、AI、密码哈希与手机号加密（S15、S16、S21） |
| C | 前端与演示：Vue 页面、查询与统计视图、AI 页面、验收中心、备份按钮、demo（S3、S6） |
| D | 安全与材料：DCL、SQL/客户端备份恢复、测试证据、报告、PPT（S17—S20） |

完整职责、复核矩阵和协作约定见 [四人分工](docs/division.md)。

## 协作约定

- 按四棒顺序交接；每棒结束写 `docs/handoff-X.md` 并达到顺序表中的交棒条件，下一棒先复跑验证命令。
- 所有数据库结构变更必须先修改 `db/` 脚本，再通知全组同步；不直接手工改表。
- 每个需求或缺陷使用独立分支，命名建议 `feat/<模块>-<成员>`、`fix/<问题>-<成员>`。
- 提交信息使用 `feat:`、`fix:`、`docs:`、`test:`、`chore:` 前缀。
- 不提交 `.env`、真实密钥、明文手机号、密码、备份导出文件或含个人信息的截图。
- 合并前至少由另一名成员复核；数据库脚本变更还需核对数据字典和验收文档。
- SQL 一律显式书写，不使用 ORM 隐藏视图、存储过程、触发器和事务实验点。

## 下一步

1. 向任课教师确认四人组是否允许，并确定答辩安排。
2. D 的代码、脚本、测试、证据、报告和 PPT 已完成并合并到本地 `main`；完整复跑命令与证据索引见 [handoff-4](docs/handoff-4.md)。
3. 答辩现场默认使用 `AI_MODE=mock` 即可；真实模式已在本机用 DeepSeek 完成 API + 浏览器两次成功联调（`mode=real`、`fallback=false`，见 [ai_real_call.txt](docs/evidence/phase5/ai_real_call.txt)），若现场切到 `real` 仍需要网络、额度和本机 `backend/.env` 中的 key。演前按 [答辩 PPT 说明](ppt/README.md) 检查数据库、FastAPI、Vite 与离线备份。
4. 真实 AI 已完成 API + 浏览器两次成功联调，见 [ai_real_call.txt](docs/evidence/phase5/ai_real_call.txt)；自动化浏览器 E2E 已补齐（[phase6](docs/evidence/phase6/)）。仍需人工/第二环境完成的是 Workbench GUI 的 Data Export/Import 演练（本轮桌面授权超时）与跨机/共享库重建，详见 [report.md](docs/report.md) 第 11 节。
