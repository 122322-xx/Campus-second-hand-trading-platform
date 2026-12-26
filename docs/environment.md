# 本地 MySQL 与 AI 密钥环境说明

**书循环项目 · 四人组协作约定**

配套方案：[project_plan_v1.md](project_plan_v1.md)

执行顺序与踩分点主责见 [project_order.md](project_order.md)。

---

## 结论

1. **四个人可以在各自电脑上安装 MySQL。**
2. 每个人本地使用同一套建库 SQL 和种子数据，方便独立开发。
3. 联调时使用一台共享 MySQL；最终答辩用一台电脑跑完整环境。
4. AI 的 API key 放在每个人自己的 `.env` 中，`.env` 不提交 Git。
5. 仓库只提交 `.env.example` 系列示例（`backend/.env.example`、`frontend/.env.example`），里面写占位符。
6. C 测试 AI 有三种方式：自己的 key、mock 模式、连接 B 正在运行的后端。
7. key 只放在后端，前端只调用自己的后端接口。

---

## 1. 每人本地 MySQL

### 1.1 每台电脑的配置

四个人都安装相同版本：

```text
MySQL 8.0.35
数据库名：bookcycle
字符集：utf8mb4
```

本地开发时，每个人的 MySQL 互不影响：

```text
A 电脑：MySQL + bookcycle
B 电脑：MySQL + bookcycle
C 电脑：MySQL + bookcycle
D 电脑：MySQL + bookcycle
```

这四份数据库是四份独立数据，不会自动同步。每个人的测试数据可以不同，但表结构要通过 Git 保持一致。

### 1.2 本地建库

安装 MySQL 后，用 root 登录，执行：

```sql
CREATE DATABASE bookcycle
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;
```

创建本地应用账号：

```sql
CREATE USER 'cx_app'@'localhost' IDENTIFIED BY '本地强密码';

GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
ON bookcycle.* TO 'cx_app'@'localhost';
```

本地开发阶段 root 只用于建库和排查问题，后端连接使用 `cx_app`。

如果四个人都通过局域网连接 A 的共享数据库，再由 A 按白名单网段创建远程账号；本地开发账号和共享库账号分开管理。

### 1.3 表结构同步规则

数据库结构和演示数据相关，Git 里提交：

```text
db/
data/
scripts/
```

不提交：

```text
MySQL data 目录
*.ibd
*.frm
*.log
.env
```

表结构变更流程：

1. 修改人改 `db/` 下的 SQL 脚本。
2. 提交代码并通知全组。
3. 其他成员拉代码后，重新执行对应脚本。
4. 所有人确认表结构版本一致。

禁止只在某一个人的 MySQL 里手工改表，却不同步 SQL 脚本。否则四个人的数据库很快会出现字段不一致。

建议约定：

- 建表脚本按编号执行：`01_tables.sql`、`02_indexes.sql`、`03_views.sql`……
- 种子数据统一放在 `data/`。
- 每个人本地导入同一份种子数据，方便复现查询结果。
- 删除数据、恢复备份、DROP 表等操作，先确认是在自己的本地测试库操作。
- 共享联调库的清库、导入、恢复操作，由当次负责人统一执行并提前通知。

---

## 2. 本地、共享、最终演示三种环境

| 环境 | 谁使用 | 数据库在哪里 | 用途 |
|---|---|---|---|
| 本地开发环境 | 每个人 | 自己电脑的 MySQL | 写代码、调试、做危险测试 |
| 共享联调环境 | 全组 | A 的电脑或指定电脑 | 多人联调、并发测试、准备演示数据 |
| 最终演示环境 | 全组 | 一台演示电脑 | 答辩现场同时运行 MySQL、后端、前端 |

最终答辩不必让四个人都开 MySQL。最稳的方式是：

```text
一台电脑：MySQL + FastAPI + 构建后的前端
其他电脑：查看材料、辅助讲解、准备备份
```

共享库只需要一个人维护，其他成员通过应用接口访问，不直接使用 root。

---

## 3. `.env` 和 `.env.example`

### 3.1 目录结构

建议：

```text
project/
├─ backend/
│  ├─ .env.example     提交到 Git
│  ├─ .env             每个人本地创建，不提交
│  └─ app/
├─ frontend/
│  ├─ .env.example     提交到 Git，只放前端公开配置
│  ├─ .env.local       每个人本地创建，只放前端公开配置，不提交
│  └─ src/
├─ db/
├─ data/
└─ .gitignore
```

### 3.2 `.env.example`

提交到 Git，内容只放占位符：

```env
APP_ENV=development

DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=bookcycle
DB_USER=cx_app
DB_PASSWORD=change_me

AI_MODE=mock
LLM_API_BASE=https://your-ai-api.example.com
LLM_API_KEY=replace_with_your_key
LLM_MODEL=your_model
```

不要在 `.env.example` 里写真实密码或真实 API key。前端另有一个只含 `VITE_API_BASE_URL` 的 `frontend/.env.example`，同样只能放公开配置。

如果本机已经设置有 `DEEPSEEK_API_KEY` 环境变量，`AI_MODE=real` 时把 `LLM_API_KEY` 留为占位符即可由后端直接读取；`LLM_API_BASE`、`LLM_MODEL` 留空时默认 `https://api.deepseek.com`、`deepseek-flash`。显式填写 `LLM_API_KEY` 时则优先使用通用 OpenAI 兼容配置。完整说明见 [后端环境变量示例](../backend/.env.example) 和 [API 手册](api.md#ai-估价)。

### 3.3 `.gitignore`

在仓库根目录加入：

```gitignore
.env
.env.*
!.env.example

backend/.env
frontend/.env.local
```

检查是否生效：

```bash
git status
```

确认 `.env` 没有出现在待提交文件列表里。不要把 `.env` 用截图、聊天记录或压缩包的形式发给别人。

### 3.4 每个人自己的 `.env`

每个人复制文件：

```powershell
Copy-Item backend\.env.example backend\.env
```

然后填写自己的值：

```env
DB_HOST=127.0.0.1
DB_NAME=bookcycle
DB_USER=cx_app
DB_PASSWORD=自己的本地密码

AI_MODE=real
LLM_API_BASE=自己申请的接口地址
LLM_API_KEY=自己的key
LLM_MODEL=自己使用的模型名
```

`.env` 只存在本机。`.env.example` 负责告诉其他人需要哪些变量，真实 `.env` 由每个人自己维护。

### 3.5 第 4 棒 D：数据库账号、备份与定时任务

1. 从示例复制 `backend/.env` 后，执行 `pwsh -NoProfile -File scripts/setup_dac.ps1`。脚本会为 `DB_PASSWORD`、`CX_AI_READER_PASSWORD`、`CX_REPORT_READER_PASSWORD`、`CX_BACKUP_PASSWORD` 生成随机值（已存在则保留，`-Rotate` 可轮换），并只在被忽略的 `backend/.env` 写入；再执行 `backend\.venv\Scripts\python.exe scripts\prepare_backend.py` 生成 `JWT_SECRET`（保留已有手机号密钥）。
2. 本机需先用 `mysql_config_editor` 建好管理员 login-path（示例名 `local`，默认值）；脚本使用 `mysql --login-path=local`，不保存管理员口令到仓库。`BACKUP_LOGIN_PATH` 可改 login-path 名；`BACKUP_DIR` 为空时默认仓库下被忽略的 `backups/`；`MYSQL_SECURE_FILE_PRIV` 为空时从 `@@secure_file_priv` 读取。
3. 备份/恢复脚本需要 Windows PowerShell 或 PowerShell 7、MySQL 客户工具（默认路径 `C:\Program Files\MySQL\MySQL Server 8.0\bin`，或用 `MYSQL_BIN` 指向 `mysql.exe`，脚本会找同目录的 `mysqldump.exe`/`mysqlimport.exe`）。本机还可用 Workbench 8.0 自带的 `mysql.exe`/`mysqldump.exe`。
4. Windows 定时任务注册：`pwsh -NoProfile -File scripts/register_backup_task.ps1`；默认任务 `BookCycle-Daily-Backup`，每天 23:30 运行。注销：`pwsh -NoProfile -File scripts/unregister_backup_task.ps1`。任务以当前用户运行，需能访问该用户的 MySQL login-path 与仓库。
5. 备份文件在 `backups/` 或 `@@secure_file_priv` 下，**不入库、不提交 Git**；`backup_record` 仅保存文件名、模式、SHA-256、状态、操作者和错误。恢复脚本默认只恢复到临时隔离库/影子表并在校验后清理，不覆盖 `bookcycle` 主库。

---

## 4. AI key 的使用规则

### 4.1 前端不接触 key

正确调用链：

```text
C 的前端
   ↓
B 的后端接口 /api/ai/price-advice
   ↓
后端从 .env 或系统环境变量读取 DEEPSEEK_API_KEY / LLM_API_KEY
   ↓
后端调用 AI，校验返回 JSON
   ↓
后端返回建议给前端
```

前端环境变量只放公开地址：

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

不要在前端放：

```env
VITE_LLM_API_KEY=...
```

`VITE_` 变量会进入浏览器代码，等同于公开。

密钥可以只存在本机进程环境变量 `DEEPSEEK_API_KEY` 中，不必复制进 `backend/.env`；两种方式都只留在后端本机，不能写进前端、文档、截图或提交的 `.env.example`。

### 4.2 每个人可以用自己的 key

可以。B、C 各自申请自己的 API key，各自放在自己电脑的 `.env` 中，互不影响。

这样 C 可以独立启动后端，测试 AI 接口和页面，不需要找 B 要 key。

如果共用一个 key，只把 key 放在共享测试机或最终演示机上，不放进 Git、不放进文档、不发到群里。API 有额度和费用，建议控制调用次数。

### 4.3 推荐的两种 AI 模式

```env
AI_MODE=mock
```

用途：

- C 调页面和接口；
- 自动化测试；
- 没有 key 时演示；
- 防止网络异常导致整个系统演示失败。

mock 模式也要返回和真实模式相同的 JSON 结构，例如：

```json
{
  "low": 15,
  "suggested": 20,
  "high": 25,
  "reasons": ["同类教材近期成交价集中在 15 到 25 元"],
  "confidence": 0.72
}
```

```env
AI_MODE=real
```

用途：

- 联调；
- AI 估价真实调用；
- 最终 demo。

如果本机已有环境变量 `DEEPSEEK_API_KEY`，只需设置 `AI_MODE=real`，`LLM_API_KEY` 保持占位符；`LLM_API_BASE`、`LLM_MODEL` 可以留空（默认 `https://api.deepseek.com`、`deepseek-flash`），也可以按本机 `GET /models` 返回的模型显式填写。使用其他兼容接口时，显式填写 `LLM_API_BASE`、`LLM_API_KEY`、`LLM_MODEL`。

后端建议这样处理：

- 启动时检查当前模式；
- `real` 模式下缺少 key 时给出明确启动提示；
- 模型超时、返回非 JSON 或字段缺失时，回退到规则估价；
- 记录模型名、提示词版本、输入摘要和耗时到 `ai_advice`；
- 模型失败时返回 `fallback=true` 和安全的 `fallback_code`，不把供应商原始响应或密钥写进响应、日志；
- 不把完整 key 写进日志。

---

## 5. B 完成代码后，C 怎么测试

### 方式一：C 使用自己的 key 和本地后端

推荐 C 按这个流程做：

1. 拉取最新代码。
2. 复制 `backend/.env.example` 为 `backend/.env`。
3. 填自己的 MySQL 密码和 API key。
4. 启动 MySQL，确认本地数据库存在。
5. 启动后端。
6. 启动前端。
7. 在页面调用 AI 估价。

优点：C 可以独立调试后端和前端；不依赖 B 的电脑开着。

### 方式二：先用 mock 模式联调页面

C 的 `.env` 设置：

```env
AI_MODE=mock
```

不填真实 key 也能验证：

- 页面是否正常展示建议价；
- 前端是否正确处理后端错误；
- JSON 字段是否符合页面结构；
- 没有 API 额度时是否还能演示。

### 方式三：C 连接 B 正在运行的后端

如果 C 暂时没有自己的 key，可以让 B 启动后端，C 的前端设置：

```env
VITE_API_BASE_URL=http://B的局域网IP:8000
```

这样 C 只运行前端，AI key 留在 B 的电脑。注意：

- B 的电脑要开着；
- 后端需要绑定局域网地址；
- 防火墙放行 8000 端口；
- 只在同一局域网或可信网络中这样做；
- 最终演示仍然要准备离线 mock 和备份数据。

---

## 6. 共享库连接示例

本地开发时：

```env
DB_HOST=127.0.0.1
```

联调时，把 `.env` 改成共享库地址：

```env
DB_HOST=192.168.x.x
```

共享库服务器需要检查：

```sql
SHOW VARIABLES LIKE 'bind_address';
```

确认 MySQL 监听局域网地址，并在 Windows 防火墙中只对专用网络放行 3306 端口。不要把 3306 暴露到公网，也不要让所有成员使用 root。

每台电脑的 `.env` 修改属于本机配置，不提交 Git。共享库部署和账号由指定管理员统一维护。

---

## 7. 最终答辩前的检查清单

- [ ] 四个人本地 MySQL 都能启动。
- [ ] 四个人本地数据库都使用同一套 `db/` 脚本。
- [ ] 本地种子数据能重复导入。
- [ ] 仓库里只有 `.env.example` 示例，没有真实 `.env`。
- [ ] `.env` 已被 `.gitignore` 忽略。
- [ ] AI key 只配置在后端或共享测试机。
- [ ] 前端只使用 `VITE_API_BASE_URL`，没有 AI key。
- [ ] C 能用 mock 模式运行 AI 页面。
- [ ] C 能用真实 key 完成一次 AI 估价。
- [ ] 共享库准备好的演示数据已经冻结。
- [ ] 最终演示电脑同时运行 MySQL、后端和前端。
- [ ] 准备好 `mysqldump` 备份和离线录屏。
- [ ] 如果 key 曾经误传 Git，已经吊销并重新生成。

---

## 8. 一句话总结

**每个人本地装 MySQL 完全可以；数据库结构用 Git 和 SQL 脚本同步；AI key 放在每个人自己的 `.env` 里，不提交 GitHub；C 可以用自己的 key、mock 模式，或者连接 B 的后端来测试。最终答辩只用一台电脑跑完整环境。**
