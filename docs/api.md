# 书循环接口手册

供 C 在本机联调。按 [后端说明](../backend/README.md) 启动，访问 [Swagger UI](http://127.0.0.1:8000/docs)。`VITE_API_BASE_URL` 设为 `http://127.0.0.1:8000`，下文业务路径均加 `/api` 前缀。健康检查 `/health` 和 `/health/db` 直接访问。

## 先跑通一单

1. 用 [演示账号](handoff-2.md#演示账号) 分别登录卖家和买家。用两个浏览器配置文件或分别保管两枚令牌。登录成功后请求头为 `Authorization: Bearer <access_token>`。Swagger 的 Authorize 只粘贴令牌本身。
2. 卖家 `POST /listings`，记录响应的 `listing_id` 和 `version`。可以用下面这条模拟数据。

```json
{
  "book_id": 1,
  "condition_grade": "GOOD",
  "original_price": "88.50",
  "sale_price": "32.50",
  "campus": "联调校区",
  "description": "少量笔记",
  "photos": []
}
```

3. 买家 `GET /listings?campus=联调校区`，点开详情后 `PUT /favorites/{listing_id}`。点击预约时，生成一次 `crypto.randomUUID()`，放进 `Idempotency-Key` 请求头，再 `POST /orders`，请求体仅含 `listing_id`。网络重试沿用该键，新预约生成新键。金额来自数据库当前售价。
4. 记录响应中的 `order_id`，卖家向 `POST /orders/{order_id}/status` 依次提交 `{"action":"CONFIRM"}`、`{"action":"COMPLETE"}`。买家用 `POST /orders/{order_id}/review` 提交 `{"rating":5,"content":"教材完整"}`。刷新订单详情核对 `events` 和 `review`。
5. 另发一本书，买家预约后提交 `{"action":"CANCEL"}`，挂牌回到 `AVAILABLE`。完成后的订单不能取消。做并发演示时，用两名买家和两个独立的键同时预约同一条新挂牌，预期一个 200、一个 409。

## 请求约定

- 除上传外使用 JSON。成功默认 200，创建资源常用 201，退出和收藏变更返回 204，后者没有正文。失败按 `code` 分支，可直接显示中文 `message`。
- 分页接口接收 `page` 和 `page_size`，默认 1 和 20，每页最多 100 条。响应字段为 `items`、`page`、`page_size`、`total`。分类、课程为下拉选项数组。
- 价格大于 0，最多两位小数，售价不高于原价。数据库存 DECIMAL，响应为 JSON 数字。时间按数据库本地时间传递。
- 登录会返回 `access_token`、`token_type`、`expires_in`（秒）及 `user`。敏感值不放入 URL、日志、截图或前端环境变量。

## 认证、书目和挂牌

| 方法和路径 | 权限 | 请求或返回 |
|---|---|---|
| POST `/auth/register` | 公开 | 学号 `student_no` 为 4–20 位数字字符串，`password` 长 8–128，另传 `nickname,campus,phone`。201，默认学生 |
| POST `/auth/login` | 公开 | `student_no,password`。停用、已删除账号不可登录 |
| GET / PATCH `/auth/me` | 已登录 / 学生 | 个人资料含 `user_id,nickname,campus,phone_masked,roles`。可修改昵称、校区、手机号 |
| POST `/auth/logout` | 已登录 | 204，撤销本次登录的令牌 |
| GET `/categories`、`/courses` | 公开 | 课程可传 `available_only=true`，用 EXISTS 筛选有公开在售教材的课程 |
| GET `/books`、`/books/{book_id}` | 公开 | 列表可分页，支持 `q,category_id,course_id`。关键词匹配书名、作者、课程或完整 ISBN |
| POST `/categories`、`/courses`、`/books` | 管理员 | 201，字段见下方 CSV 表头，JSON 中无需主键。返回新主键 |
| PUT `/categories/{category_id}`、`/courses/{course_id}`、`/books/{book_id}` | 管理员 | 全量更新，请求字段与创建一致 |
| GET `/listings` | 公开 | 在售分页。除书目筛选外支持 `campus,condition_grade,min_price,max_price`。`sort` 可取 `latest,price_asc,price_desc` |
| GET `/listings/{listing_id}` | 公开 | 公开视图详情，含状态、`seller_nickname,book_id,version,cover_url,photos`。列表仅含封面 |
| GET `/me/listings` | 学生 | 本人的全部挂牌分页，含下架、已预约和已成交记录 |
| POST `/listings` | 学生 | 201。成色取 `NEW,LIKE_NEW,GOOD,FAIR,POOR`。说明和最多 8 个 HTTP(S) 图片地址可选 |
| PATCH `/listings/{listing_id}` | 本人 | 改价示例 `{"version":0,"sale_price":"29.90"}`。可同时改 `description,photos`，传空数组清空图片。上下架需单独传 `version,status`，状态取 `OFFLINE` 或 `AVAILABLE` |
| PUT / DELETE `/favorites/{listing_id}` | 学生 | 收藏 / 取消，重复操作返回 204 |
| GET `/favorites` | 学生 | 本人收藏的挂牌分页 |

## 订单、统计与管理

| 方法和路径 | 权限 | 请求或返回 |
|---|---|---|
| POST `/orders` | 学生 | 见上方第 3 步。键长 1–64，允许英文字母、数字及 `_.:-`。返回 `order_id,order_no,listing_id,buyer_id,seller_id,amount,status,version,replayed`，同键重放为 true |
| GET `/orders` | 学生 | 本人订单分页，`side=all/buyer/seller`，`status` 可取 `RESERVED,CONFIRMED,COMPLETED,CANCELLED,EXPIRED` |
| GET `/orders/{order_id}` | 双方 | 订单详情含 `expires_at,events,review`，非参与人返回 404 |
| POST `/orders/{order_id}/status` | 双方 | 卖家确认或完成，双方均可取消预约中或已确认订单。返回新状态 |
| POST `/orders/{order_id}/review` | 买家 | 201。成交后仅一次，`rating` 为 1–5 整数，`content` 可选 |
| GET `/stats/course-prices` | 公开 | `v_course_price_stats` 分页，可按 `course_id` 筛选，含成色、样本数和均价、最低价、最高价 |
| GET `/stats/cheapest` | 公开 | 对公开在售挂牌做窗口排名，每门课取最低三条后分页，`price_rank` 从 1 开始 |
| GET `/stats/overview` | 公开 | `categories,months,repeat_buyers,hot_keywords`。统计有记录的最近 24 个月。热词仅计首屏匹配到目录的关键词，MEMORY 缓存重启清空 |
| GET `/admin/acceptance` | 管理员、审计员 | 应用会话、行数、视图、过程、触发器、索引和最近备份记录。元数据按账号权限可见，触发器列表可能为空，可用事件和审计核对实际效果 |
| GET `/admin/events`、`/admin/audit` | 管理员、审计员 | 分页，分别按 `order_id` 或 `listing_id` 过滤。可传 `start,end`，含起不含止，例 `2026-12-26T09:00:00`。改价的 `detail_json` 是 JSON 字符串 |
| POST `/admin/expire` | 管理员 | 不带参数。按数据库当前时间批量释放已到期且未确认的预约，返回 `expired_orders`。会影响所有符合条件的记录 |
| POST `/admin/import/{resource}` | 管理员 | multipart 表单字段 `file`，UTF-8 CSV，最多 2 MiB、2000 条数据。返回 `resource,inserted,skipped,audit_id` |

CSV 文件首行必须按下表顺序排列。可在最前面加对应的主键列。若主键及数据完全相同就跳过，冲突或出错则整批回滚。用户、角色和交易历史仅由本机初始化脚本导入。

| resource | 可选首列 | 必需表头 |
|---|---|---|
| categories | `category_id` | `category_name,description,sort_order` |
| courses | `course_id` | `course_code,course_name` |
| books | `book_id` | `isbn,title,author,category_id,course_id` |

## 错误处理

例如 `{"code":"VERSION_CONFLICT","message":"挂牌状态或版本已变化，请刷新"}`。校验失败可能附带 `fields`，CSV 行错误附带 `line`。

| HTTP | 常用 code | 前端处理 |
|---|---|---|
| 401 | `LOGIN_REQUIRED,LOGIN_FAILED,INVALID_TOKEN` | 检查登录信息或重新登录 |
| 403 | `FORBIDDEN,INACTIVE,NOT_SELLER,ONLY_SELLER_CAN_CONFIRM,ONLY_SELLER_CAN_COMPLETE,ONLY_BUYER_CAN_REVIEW` | 按角色和订单身份隐藏无权操作 |
| 404 | `NOT_FOUND,LISTING_NOT_FOUND,ORDER_NOT_FOUND` | 记录不可见或已不存在 |
| 409 | `LISTING_NOT_AVAILABLE,BUYER_CANNOT_BE_SELLER,SELLER_NOT_ACTIVE` | 刷新挂牌，禁止自己预约 |
| 409 | `IDEMPOTENCY_KEY_CONFLICT,RETRY_TRANSACTION` | 已占用的键不能挪给其他请求。事务冲突重试原预约时保留原键 |
| 409 | `VERSION_CONFLICT,LISTING_STATE_CONFLICT,ORDER_STATE_CONFLICT` | 重新取最新状态及版本，请用户确认后再改价 |
| 409 | `DUPLICATE,INVALID_ORDER_TRANSITION,RESERVATION_EXPIRED,REVIEW_REQUIRES_COMPLETED_ORDER` | 显示原因，检查订单状态或重复数据 |
| 413 / 422 | `FILE_TOO_LARGE,CSV_ROW_ERROR,CSV_ENCODING,VALIDATION_ERROR,PRICE_RANGE,TIME_RANGE,CONSTRAINT_ERROR` | 修正字段或文件再提交 |
| 503 | `DATABASE_ERROR,CONFIG_ERROR,SEED_MISSING` | 检查服务、配置和初始化数据 |
