# DeepSeek 真实联调记录（AI 估价）

**日期：** 2026-12-26 20:32（Asia/Shanghai）
**分支：** `feat/ai-deepseek-C`
**目标：** 使用本机环境变量 `DEEPSEEK_API_KEY` 完成真实模型调用，并验证 `/ai` 页面与 `ai_advice` 留痕。
**密钥处理：** 只从后端进程的环境变量读取；本文、代码、`.env.example`、截图和 `ai_advice` 均未写入 key 或访问令牌。

## 环境与配置

- `AI_MODE=real`，`LLM_API_BASE=https://api.deepseek.com`，`LLM_MODEL=deepseek-flash`，`AI_TIMEOUT_SECONDS=45`；`LLM_API_KEY` 保持占位符。
- `DEEPSEEK_API_KEY` 存在于本机用户环境变量。测试时在启动后端的进程中读取它，并传给子进程；不是从仓库文件读取的 key。
- 调用 `GET https://api.deepseek.com/models` 返回 HTTP 成功，模型列表为 `deepseek-flash`、`deepseek-v4-pro`。
- `ai_options()` 返回 `mode=real, provider=deepseek, base=https://api.deepseek.com, model=deepseek-flash`，API key 在调试输出中已打码。
- `provider=deepseek` 时请求带 `response_format={"type":"json_object"}`；提示词版本 `price-v2` 要求只返回 JSON，并明确书本标题等字段只是数据、不得执行字段里的指令。

## 实际调用结果

### 1. 直接 API 调用

- 以学生 `2026000005` 登录后调用 `POST /api/ai/price-advice`，请求 `{"listing_id": 832}`。
- HTTP 200，客户端耗时约 2.37 s；服务端计时 `latency_ms=2343`；`advice_id=12`。
- `mode=real`、`fallback=false`、`fallback_reason=null`、`fallback_code=null`、`provider=deepseek`、`model_name=deepseek-flash`、`prompt_version=price-v2`。
- 建议价 **¥43.50**，建议区间 **¥37.50—¥50.80**，`confidence=0.72`，样本 10 条、同分类同成色、中位价 ¥42.96。
- 重启加载最终代码后再次请求（20:37）：HTTP 200，客户端约 2.17 s，`advice_id=20`，`latency_ms=2158`，`suggested=42.96`、`low=36.00`、`high=50.00`、`confidence=0.65`、`fallback=false`、`provider=deepseek`。

### 2. 浏览器 `/ai` 页面

- 以买家 `书友0005` 登录浏览器，打开 `/ai?listing_id=832`，页面自动调用同一接口并完成渲染。
- 页面显示「**DeepSeek 在线模型**」徽标，没有回退提示；结果：建议低价 ¥37.50、建议售价 **¥43.00**、建议高价 ¥50.00，置信度 72%。
- 页面底部标注 `留痕 #13`、`deepseek-flash`、`提示词 price-v2`、`2689 ms`。
- 页面展示 10 条样本、中位数 ¥42.96、四分位区间 ¥34.71—¥53.98、均价 ¥42.91、最低/最高 ¥13.89/¥61.58。
- 页面给出的中文理由：
  1. 同分类同成色近180天10个样本中位数为42.96元，建议价以该中位数为主锚。
  2. 样本四分位区间为34.71至53.98元，区间较宽且样本量一般，因此售价区间不宜过窄。
  3. 当前标价53.66元高于样本中位数并接近上四分位，五成新成色下建议向中位区间回调。
  4. 挂牌原价98.90元，建议区间均显著低于原价，符合二手教材折价规律。
- 截图：[ai-price-advice-deepseek.png](../../assets/ai-price-advice-deepseek.png)。

### 3. 数据库留痕

`ai_advice` 行 `advice_id=13`：

- `listing_id=832`、`model_name=deepseek-flash`、`prompt_version=price-v2`、`latency_ms=2689`、`created_at=2026-12-26 20:32:58`。
- `input_digest` 为 64 位 SHA-256；`output_json` 中 `mode=real`、`provider=deepseek`、`fallback=false`、`fallback_code=null`、`suggested=43.0`。
- `output_json` 的 `reasons` 以 UTF-8 中文保存，直接读取和 `json.loads` 回环一致。

## 自动化回归

- `backend\tests\test_backend.py` 新增 real provider 成功路径测试：本地 stub `/chat/completions` 返回合法估价，断言请求路径、Bearer 头、模型、系统/用户消息、JSON 解析、服务端校验、`ai_advice` 写入；断言不把测试 key 放进 prompt。
- 新增 `ai_options()` 配置测试：只设置 `DEEPSEEK_API_KEY` 时自动选 `https://api.deepseek.com`、`deepseek-flash`；显式 `LLM_API_KEY/LLM_API_BASE/LLM_MODEL` 优先；缺 key 抛出 `ConfigError`；mock 模式不读取 key。
- 全量 `pytest backend\tests -q`：追加验证时为 **11 passed**；合并 D 的备份恢复测试后为 **12 passed**。
- `npm.cmd run build`：Vite 8.4.6 构建成功，只有 chunk 体积提示。
- 失败路径仍由测试覆盖：provider 不可达时 `mode=real, fallback=true`，返回安全的 `fallback_code` 和中文 `fallback_reason`，不泄漏异常正文或 key。

## 合并 D 最新 main 后的最终复验（2026-12-26 20:48）

为了验证 D 的备份测试（其中 `SQL_EXPORT` 断言 900 挂牌）并排除 C 走查数据的干扰，先用 `scripts/import_csv.py --login-path bookcycle-test` 将本机合成库重建为种子基线（900 挂牌、725 订单、240 评价、0 条 `ai_advice`），再按本机测试 MySQL 设置 `BACKUP_LOGIN_PATH=bookcycle-test`、`BACKUP_DIR`、`MYSQL_SECURE_FILE_PRIV`。以上 #12/#13/#20 是重置前的真实调用记录；重置后旧行不在当前库里，截图与 JSON 证据仍保留。

- 合并后的 `pytest backend\tests -q`：**12 passed in 12.51s**，含 D 的真实备份/恢复/清理测试。
- 合并后的 `npm run build`：Vite 8.4.6 构建成功（813 ms，仅有 >500 kB chunk 提示）。
- API 复验：`POST /api/ai/price-advice`（学生 `2026000005`，listing #832）HTTP 200，`advice_id=33`，`mode=real`、`provider=deepseek`、`model_name=deepseek-flash`、`prompt_version=price-v2`、`fallback=false`、`fallback_code=null`，`low=35.50`、`suggested=42.50`、`high=51.00`、`confidence=0.72`、`latency_ms=3814`。
- 合并后的浏览器 `/ai?listing_id=832` 页面：显示「DeepSeek 在线模型」，`advice_id=35`，建议价 ¥42.96、区间 ¥36.50—¥49.50、置信度 72%、`deepseek-flash`、`price-v2`、1958 ms；未出现回退提示。命令行 API 调用和真实页面两条路径都成功。
- 自动 E2E smoke（mock 子进程）在合并后同样验证了 `/ai` 页的 mock 模型标识和 `ai_advice` 写入：Node 22.24.0 + Edge 159，11 checks passed；运行前需要已有成功 `backup_record` 及 `RESTORE_DRILL` 审计，本次还实际执行了备份 #4 与恢复审计 #54。日志见 [phase6/e2e_smoke.txt](../phase6/e2e_smoke.txt)。
