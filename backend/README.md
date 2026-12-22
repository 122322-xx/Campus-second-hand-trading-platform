# 后端（FastAPI）

> 状态：待实现。本目录目前只有规划说明。

## 目标

提供书循环平台的全部业务 API，使用显式 SQL 和事务连接 MySQL，使视图、存储过程、触发器、权限与并发控制能够直接演示和验收。

## 计划技术栈

- Python 3.12+、FastAPI、Uvicorn
- mysql-connector-python
- Pydantic v2
- Argon2id（`argon2-cffi`）
- AES-256-GCM 与 HMAC（`cryptography`）
- pytest、httpx

## 计划目录

```text
backend/
├── app/
│   ├── main.py              FastAPI 入口
│   ├── config.py            环境变量读取
│   ├── db.py                连接与事务工具
│   ├── security.py          密码、手机号、JWT 工具
│   ├── dependencies.py      身份认证与角色校验
│   ├── schemas/             Pydantic 请求/响应模型
│   ├── api/                 路由
│   └── services/            业务逻辑与 SQL
├── tests/
├── requirements.txt
└── README.md
```

## 计划 API 分组

- 认证：注册、登录、当前用户、修改个人资料
- 教材与挂牌：书目查询、发布、编辑、下架、图片、详情、搜索
- 收藏：收藏与取消收藏
- 订单：预约、确认、完成、取消、我的订单
- 评价：完成订单后的买家评价
- AI 估价：获取建议价并写入 `ai_advice`
- 统计：课程成交价、分类挂牌量、月度订单等
- 管理：CSV 导入、备份、权限健康检查、验收中心数据

## 关键实现约定

- 不默认允许跨库事务、拼接 SQL 或使用 ORM。
- 订单预约调用 `sp_claim_listing`，状态变化调用 `sp_change_order_status`。
- 请求重试携带同一个 `Idempotency-Key`，重复请求返回同一订单。
- 手机号、密码明文不出现在日志、异常、响应和数据库中。
- 公共接口只返回脱敏手机号；管理员接口也受角色控制。
- 应用账号 `cx_app` 不使用 root，权限由 `db/` 中 DCL 脚本配置。
- 端到端测试需在真实 MySQL 上运行；单元测试不应假装完成了数据库验收。

## 当前状态

- [ ] 依赖清单与配置读取
- [ ] 数据库连接、事务封装
- [ ] 认证与 RBAC
- [ ] 挂牌、搜索、收藏
- [ ] 订单存储过程接入
- [ ] 评价与 AI 估价
- [ ] 管理、导入和备份接口
- [ ] pytest 与双连接并发测试说明
