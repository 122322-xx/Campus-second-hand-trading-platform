# 书循环 —— 校园二手教材预约与循环平台

> 数据库系统综合实验大作业 · 四人组项目仓库  
> 项目定位：线上预约 + 线下见面的校园二手教材流转平台，不接真实支付。

## 当前状态

本仓库目前完成了**项目骨架、设计文档、阶段一初始数据与环境预检，以及阶段二数据库地基**。数据库层（16 张表、4 个视图、索引、3 个存储过程、4 个触发器、CSV 导入与查询样例）已在本机 MySQL 8.0.35 上验证；FastAPI 后端、Vue 前端、DCL、正式备份恢复、报告和 PPT 仍待后续成员实现。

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
- [ ] 第 2 棒 B：后端、存储过程与触发器接口接入、并发、AI 与加密（04/05 的 SQL 层已先行交付，B 仍需接口与独立验收）
- [ ] 第 3 棒 C：前端主流程、查询/统计页、验收中心与演示
- [ ] 第 4 棒 D：DCL、备份恢复、测试证据、报告与 PPT
- [ ] 报告、PPT 与答辩材料

> S1、S2、S4—S16 中的数据库层已完成本机验证并进入待验收/进行中状态；S3、S6 页面、S15/S16 接口接入、S21 完整并发、S17—S20 权限与备份恢复仍待后续棒次。未将 S17—S20 标记为已实现，详细状态见 [验收对照表](docs/acceptance.md)。

## 四棒接力

不按固定周数排，按 **A → B → C → D** 顺序交接。上一棒必须让交付物可运行、写好 `docs/handoff-x.md`，下一棒接手后先复跑上一棒的验证命令。

| 棒次 | 执行人 | 核心工作 | 踩分点主责 |
|---|---|---|---|
| 第 1 棒 | A | 需求、ER、数据字典、建表、约束、索引、视图、种子数据、基础查询 | S1、S2、S4、S5、S7、S8—S14 |
| 第 2 棒 | B | 后端、认证、挂牌与订单、存储过程、触发器、事务、幂等、并发、AI 接口、密码哈希与手机号加密 | S15、S16、S21 |
| 第 3 棒 | C | 前端主流程、视图查询页、统计页、AI 页面、验收中心、备份按钮、现场 demo | S3、S6 |
| 第 4 棒 | D | DAC、SQL 备份、客户端备份、恢复演练、测试证据、报告、PPT、最终收尾 | S17—S20 |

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
- 联调时使用一台共享 MySQL；最终答辩用一台电脑同时运行 MySQL、FastAPI 和构建后的前端。
- 后端配置放在本机 `backend/.env`，从 [backend/.env.example](backend/.env.example) 复制；该文件已被 Git 忽略。
- 前端只提交公开示例 [frontend/.env.example](frontend/.env.example)，真实配置放本机 `frontend/.env.local`，其中只能出现 API 地址等可公开信息。
- AI 密钥只放后端 `.env`；`AI_MODE=mock` 可在无 key 时联调和兜底，`AI_MODE=real` 用于真实调用。
- 仓库不提交任何真实 `.env`、数据库密码、AI key、备份导出文件或含个人信息的截图。

完整说明见 [本地 MySQL 与 AI 密钥环境说明](docs/environment.md)。

## 仓库结构

```text
.
├── backend/                 FastAPI 后端（待实现）
│   ├── .env.example         后端环境变量示例（可提交）
│   └── .env                 本机真实配置（不提交）
├── frontend/                Vue 3 前端（待实现）
│   └── .env.example         前端公开配置示例
├── db/                      已实现 01—05、07、08；06 DCL、09 备份恢复待 D
├── data/                    D 生成的 10 个 CSV、manifest 与数据说明；已导入验证
├── scripts/                 环境预检、数据生成、CSV 导入；备份/并发/权限脚本待后续
├── docs/                    设计文档、验收对照、预检/验证证据、handoff-1
├── ppt/                     15 分钟答辩 PPT（待实现）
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
| [交棒记录模板](docs/handoff-template.md) | 每棒结束时填写启动方式、验证命令、已通过测试和遗留问题 |
| [文档索引](docs/README.md) | 按阅读顺序整理全部设计文档 |

## 技术栈（计划）

| 层级 | 选型 |
|---|---|
| 数据库 | MySQL 8.0.35、InnoDB、utf8mb4；数据库名 `bookcycle`；热词缓存表使用 MEMORY + HASH 索引 |
| 后端 | Python 3.12、FastAPI、Uvicorn、mysql-connector-python、Pydantic |
| 前端 | Vue 3、Vite、Element Plus、Axios、ECharts |
| 安全 | Argon2id、AES-256-GCM、HMAC-SHA256、RBAC |
| AI | 兼容 OpenAI 的接口；`AI_MODE=mock/real`；密钥只通过后端环境变量配置 |
| 数据与运维 | CSV 导入、`LOAD DATA`、`SELECT ... INTO OUTFILE`、`mysqldump`、MySQL Workbench |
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
2. B 从 [handoff-1](docs/handoff-1.md) 接手：先复跑 CSV 导入和查询核验，再实现 FastAPI 认证、管理员 CSV 上传接口、预约/状态 API、AI/加密和并发实验；使用 D 本地生成的演示 `PHONE_ENC_KEY`、`PHONE_HMAC_KEY` 联调，密钥不进入 Git。
3. C 接入查询、统计、AI 与验收页面时复用 `db/03_views.sql` 的视图和 `db/08_queries.sql` 的 SQL，不写死样例数据。
4. D 的正式 DCL、SQL/客户端备份、恢复演练、报告与 PPT 仍待 B/C 的接口和页面就绪后推进；阶段一的临时库预检不等于 S17—S20 正式验收。继续按 [四棒接力顺序表](docs/project_order.md) 与 [验收证据](docs/acceptance.md) 补齐证据。
