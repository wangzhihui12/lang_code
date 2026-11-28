# 商城后台 · 前端接口文档

> 本文档描述前端已对接（当前为 Mock，后端就绪后取消注释即可启用）的所有接口。
> 后端技术栈：FastAPI + SQLAlchemy(async) + PostgreSQL(pgvector)。
> 约定：所有响应为 JSON；鉴权接口使用 `Authorization: Bearer <access_token>`。

## 目录

1. [通用约定](#一通用约定)
2. [数据模型字段](#二数据模型字段)
3. [认证 Auth](#三认证-auth)
4. [智能客服 Chat](#四智能客服-chat)
5. [退款审核 Admin](#五退款审核-admin)
6. [会话记录 Admin](#六会话记录-admin)
7. [商品 Products](#七商品-products)
8. [订单 Orders](#八订单-orders)
9. [评论 Reviews](#九评论-reviews)
10. [知识库 Knowledge](#十知识库-knowledge)
11. [用户与权限 Admin](#十一用户与权限-admin)
12. [角色权限矩阵](#十二角色权限矩阵)
13. [前端对接方式](#十三前端对接方式)

---

## 一、通用约定

### 1.1 基础地址

- 前端通过 `VITE_API_BASE_URL`（默认 `/api`）访问，Vite 开发代理转发到 `http://localhost:8000`。
- 生产环境可配置为后端实际域名。

### 1.2 鉴权

除 `POST /auth/token`、`POST /auth/refresh` 外，所有接口都需要请求头：

```
Authorization: Bearer <access_token>
```

### 1.3 统一错误响应

```json
{ "detail": "错误说明" }
```

| HTTP 状态码 | 含义 |
|---|---|
| 401 | 未登录 / Token 失效 |
| 403 | 角色权限不足 |
| 404 | 资源不存在 |
| 422 | 参数校验失败（FastAPI 默认格式） |

### 1.4 分页约定

列表接口统一返回：

```json
{
  "list": [],
  "total": 100,
  "page": 1,
  "page_size": 10
}
```

请求参数统一：`page`（从 1 开始）、`page_size`（默认 10）。

---

## 二、数据模型字段

### 2.1 User（users）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | UUID | 主键 |
| username | string | 唯一登录名 |
| hashed_password | string | bcrypt 哈希（**接口不返回**） |
| role | string | `agent` / `reviewer` / `admin` |
| display_name | string | 显示名（前端展示用，可选） |
| is_active | boolean | 是否启用 |
| created_at | datetime(ISO8601) | 创建时间 |

### 2.2 Product（products）

| 字段 | 类型 | 说明 |
|---|---|---|
| product_id | string | 主键（如 `P1001`） |
| name | string | 商品名称，支持模糊搜索 |
| sku | string | SKU |
| price | number | 价格（保留 2 位小数） |
| stock | integer | 库存 |
| description | string | 商品详情 |

### 2.3 Order（orders）

| 字段 | 类型 | 说明 |
|---|---|---|
| order_id | string | 主键 |
| user_id | string | 用户标识 |
| product_id | string | 关联商品 |
| product_name | string | **返回时联表补充**，前端展示用 |
| amount | number | 支付金额 |
| delivery_status | string | `unsigned`（未签收）/ `signed`（已签收） |
| logistics_info | object | 物流详情，见下 |
| created_at | datetime | 下单时间 |

`logistics_info` 结构：

```json
{
  "company": "顺丰速运",
  "tracking_no": "SF1029384756",
  "status": "运输中",
  "latest": "包裹已到达【杭州转运中心】，正在派送",
  "updated_at": "2026-11-06T08:30:00.000Z"
}
```

### 2.4 Review（reviews）

| 字段 | 类型 | 说明 |
|---|---|---|
| review_id | string | 主键 |
| product_id | string | 关联商品 |
| product_name | string | **返回时补充** |
| user_id | string | 评论用户 |
| rating | integer | 评分 1-5 |
| content | string | 评论内容 |
| created_at | datetime | 评论时间 |

### 2.5 Knowledge（knowledge_base，pgvector）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 主键 |
| content | string | 文档片段 |
| source | string | 来源文件 |
| metadata | object | 元数据（如 `{ "category": "退款" }`） |
| embedding | vector | 由后端生成，前端不传 |
| created_at | datetime | 创建时间 |

### 2.6 RefundReview（refund_reviews）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | string | 主键（审核单号） |
| order_id | string | 关联订单 |
| user_id | string | 用户 |
| product_name | string | **返回时补充** |
| amount | number | 金额快照 |
| reason | string | 用户/Agent 退款理由 |
| status | string | `pending` / `pending_manual` / `approved` / `rejected` |
| risk_level | string | `normal` / `high` |
| delivery_status_snapshot | string | 签收状态审计快照 |
| agent_session_id | string | 关联会话 ID |
| agent_reasoning | string | Agent 审核依据说明 |
| review_remark | string | 审核备注（可选） |
| created_at | datetime | 创建时间 |
| reviewed_at | datetime \| null | 审核时间 |
| reviewer_id | string \| null | 审核人 |

### 2.7 Session / Message

| 字段 | 类型 | 说明 |
|---|---|---|
| session_id | string | 会话 ID（thread_id） |
| user_id | string | 所属用户 |
| title | string | 会话标题 |
| message_count | integer | 消息数量 |
| last_message | string | 最后一条消息摘要 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |
| messages | Message[] | 消息列表（详情接口返回） |

`Message` 结构：

| 字段 | 类型 | 说明 |
|---|---|---|
| role | string | `user` / `assistant` |
| content | string | 消息内容 |
| created_at | datetime | 发送时间 |

---

## 三、认证 Auth

### 3.1 登录

`POST /auth/token`　角色：无

请求（`application/x-www-form-urlencoded`，OAuth2 Password Flow）：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| username | string | 是 | 登录名 |
| password | string | 是 | 密码 |

> 前端当前以 JSON 调用 Mock；接后端时若使用 `OAuth2PasswordRequestForm`，需改为 `URLSearchParams` 提交。

响应 200：

```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "user": {
    "id": "u-agent-0001",
    "username": "kefu",
    "role": "agent",
    "display_name": "客服·小美",
    "is_active": true,
    "created_at": "2026-02-11T09:00:00.000Z"
  }
}
```

失败：`401 {"detail": "用户名或密码错误"}`（不区分用户不存在/密码错误）。

### 3.2 获取当前用户

`GET /auth/me`　角色：登录用户

响应 200：`User` 对象（不含密码）。

### 3.3 刷新 Token

`POST /auth/refresh`　角色：无

请求体：

```json
{ "refresh_token": "eyJhbGciOi..." }
```

响应 200：

```json
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }
```

### 3.4 登出

`POST /auth/logout`　角色：登录用户

请求体：

```json
{ "refresh_token": "eyJhbGciOi..." }
```

响应 200：`{ "success": true }`（将 Refresh Token 标记为已撤销）。

---

## 四、智能客服 Chat

### 4.1 发送消息

`POST /chat`　角色：`agent` / `admin`

请求体：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| message | string | 是 | 用户消息 |
| session_id | string | 否 | 会话 ID；为空则新建会话 |

响应 200：

```json
{
  "reply": "为你找到以下商品：\n· [P1001] AirPods Pro 2 蓝牙耳机 · ¥1899",
  "session_id": "sess-abc123",
  "intent": "search_product",
  "references": [
    { "source": "退款政策.md", "content": "商品在未签收状态下可申请无理由退款……" }
  ],
  "refund_review": {
    "id": "RF-20261116-0001",
    "order_id": "ORD-20261105-0002",
    "amount": 899.0,
    "status": "pending",
    "risk_level": "normal",
    "delivery_status_snapshot": "unsigned"
  }
}
```

字段说明：

| 字段 | 类型 | 说明 |
|---|---|---|
| reply | string | Agent 回复文本 |
| session_id | string | 会话 ID（回传，前端用于多轮） |
| intent | string | 命中的意图：`search_product` / `get_order` / `get_reviews` / `refund` / `rag` / `chat` |
| references | array | RAG 引用来源（仅知识问答时返回，可为空） |
| refund_review | object \| null | 若本次创建了退款审核单则返回其摘要 |

> 说明：`user_id` 由后端从 JWT 解析，前端不传；Agent 工具内部使用该 `user_id` 查询/创建订单与退款，确保只能操作本人数据。

---

## 五、退款审核 Admin

### 5.1 退款审核列表

`GET /admin/refund-reviews`　角色：`reviewer` / `admin`

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| status | string | 否 | 过滤：`pending` / `pending_manual` / `approved` / `rejected`，空为全部 |
| page | integer | 否 | 页码，默认 1 |
| page_size | integer | 否 | 每页数量，默认 10 |

响应 200：分页结构，`list` 元素为 `RefundReview`（含 `agent_reasoning`、`delivery_status_snapshot`、`product_name`）。

### 5.2 通过审核

`POST /admin/refund-reviews/{id}/approve`　角色：`reviewer` / `admin`

请求体（可选）：

```json
{ "reason": "审核通过备注" }
```

响应 200：更新后的 `RefundReview`（`status=approved`，写入 `reviewed_at`、`reviewer_id`）。
> 后端应在此处调用退款服务执行实际退款。

### 5.3 拒绝审核

`POST /admin/refund-reviews/{id}/reject`　角色：`reviewer` / `admin`

请求体：

```json
{ "reason": "订单已签收，不符合退款条件" }
```

响应 200：更新后的 `RefundReview`（`status=rejected`）。

---

## 六、会话记录 Admin

### 6.1 会话列表

`GET /admin/sessions`　角色：`reviewer` / `admin`

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| keyword | string | 否 | 按标题 / 会话ID / 内容搜索 |

响应 200：

```json
{
  "list": [
    {
      "session_id": "sess-demo-0001",
      "user_id": "u-agent-0001",
      "title": "关于 Nike 跑步鞋退款",
      "message_count": 4,
      "last_message": "退款审核已提交，审核单号 RF-20261116-0001",
      "created_at": "2026-11-16T10:15:00.000Z",
      "updated_at": "2026-11-16T10:20:00.000Z"
    }
  ],
  "total": 3
}
```

### 6.2 会话消息详情

`GET /admin/sessions/{session_id}/messages`　角色：`reviewer` / `admin`

响应 200：

```json
{
  "session_id": "sess-demo-0001",
  "user_id": "u-agent-0001",
  "messages": [
    { "role": "user", "content": "帮我找一下那个跑步鞋", "created_at": "2026-11-16T10:15:00.000Z" },
    { "role": "assistant", "content": "为你找到：……", "created_at": "2026-11-16T10:15:10.000Z" }
  ]
}
```

> 后端从 LangGraph checkpointer（`AsyncPostgresSaver`）读取，按 `thread_id=session_id` 还原。

---

## 七、商品 Products

### 7.1 商品列表

`GET /products`　角色：登录用户

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| keyword | string | 否 | 按名称 / SKU 模糊搜索 |
| page | integer | 否 | 页码 |
| page_size | integer | 否 | 每页数量 |

响应 200：分页结构，`list` 元素为 `Product`。

### 7.2 商品详情

`GET /products/{product_id}`　角色：登录用户

响应 200：`Product`。

### 7.3 新增商品

`POST /products`　角色：`admin`（建议）

请求体：

```json
{
  "product_id": "P1007",
  "name": "机械键盘",
  "sku": "SKU-KB-007",
  "price": 399.0,
  "stock": 88,
  "description": "87 键热插拔"
}
```

> `product_id` 可留空由后端生成。

响应 200/201：新建的 `Product`。

### 7.4 更新商品

`PUT /products/{product_id}`　角色：`admin`（建议）

请求体同新增（字段可选）。响应 200：更新后的 `Product`。

### 7.5 删除商品

`DELETE /products/{product_id}`　角色：`admin`（建议）

响应 200：`{ "success": true }`。

---

## 八、订单 Orders

### 8.1 订单列表

`GET /orders`　角色：登录用户

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| keyword | string | 否 | 按订单号 / 商品ID / 商品名搜索 |
| delivery_status | string | 否 | `unsigned` / `signed` |
| page | integer | 否 | 页码 |
| page_size | integer | 否 | 每页数量 |

响应 200：分页结构，`list` 元素为 `Order`（含 `product_name`）。

### 8.2 订单详情

`GET /orders/{order_id}`　角色：登录用户

响应 200：`Order`（含实时 `delivery_status` 与 `logistics_info`）。

---

## 九、评论 Reviews

### 9.1 评论列表

`GET /reviews`　角色：登录用户

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| product_id | string | 否 | 按商品筛选 |
| page | integer | 否 | 页码 |
| page_size | integer | 否 | 每页数量 |

响应 200：分页结构，`list` 元素为 `Review`（含 `product_name`）。

---

## 十、知识库 Knowledge

### 10.1 知识列表

`GET /knowledge`　角色：`admin`

Query 参数：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| keyword | string | 否 | 按内容 / 来源搜索 |

响应 200：

```json
{
  "list": [
    {
      "id": "K-0001",
      "content": "退款政策：……",
      "source": "退款政策.md",
      "metadata": { "category": "退款" },
      "created_at": "2026-10-01T09:00:00.000Z"
    }
  ],
  "total": 4
}
```

### 10.2 新增知识片段

`POST /knowledge`　角色：`admin`

请求体：

```json
{
  "content": "退款到账时间：微信/支付宝 1-3 个工作日……",
  "source": "退款政策.md",
  "metadata": { "category": "退款" }
}
```

> 后端保存文本后调用 embedding 模型生成向量并写入 `knowledge_base`（pgvector），无需前端传向量。

响应 200/201：新建的 Knowledge。

### 10.3 删除知识片段

`DELETE /knowledge/{id}`　角色：`admin`

响应 200：`{ "success": true }`。

---

## 十一、用户与权限 Admin

### 11.1 用户列表

`GET /admin/users`　角色：`admin`

响应 200：

```json
{
  "list": [
    {
      "id": "u-agent-0001",
      "username": "kefu",
      "role": "agent",
      "display_name": "客服·小美",
      "is_active": true,
      "created_at": "2026-02-11T09:00:00.000Z"
    }
  ],
  "total": 3
}
```

### 11.2 新增用户

`POST /admin/users`　角色：`admin`

请求体：

```json
{
  "username": "kefu02",
  "display_name": "客服·小明",
  "password": "初始密码",
  "role": "agent"
}
```

响应 200/201：新建的 User（不含密码）。

### 11.3 启用 / 禁用用户

`PATCH /admin/users/{id}`　角色：`admin`

请求体：

```json
{ "is_active": false }
```

响应 200：更新后的 User。

---

## 十二、角色权限矩阵

| 接口 | 方法 | agent | reviewer | admin |
|---|---|:--:|:--:|:--:|
| `/auth/token` | POST | 公开 | 公开 | 公开 |
| `/auth/me` | GET | ✅ | ✅ | ✅ |
| `/auth/refresh` | POST | 公开 | 公开 | 公开 |
| `/auth/logout` | POST | ✅ | ✅ | ✅ |
| `/chat` | POST | ✅ | ❌ | ✅ |
| `/admin/refund-reviews` | GET | ❌ | ✅ | ✅ |
| `/admin/refund-reviews/{id}/approve` | POST | ❌ | ✅ | ✅ |
| `/admin/refund-reviews/{id}/reject` | POST | ❌ | ✅ | ✅ |
| `/admin/sessions` | GET | ❌ | ✅ | ✅ |
| `/admin/sessions/{id}/messages` | GET | ❌ | ✅ | ✅ |
| `/products` | GET/POST/PUT/DELETE | 读 | 读 | ✅ |
| `/orders` | GET | ✅ | ✅ | ✅ |
| `/reviews` | GET | ✅ | ✅ | ✅ |
| `/knowledge` | GET/POST/DELETE | ❌ | ❌ | ✅ |
| `/admin/users` | GET/POST/PATCH | ❌ | ❌ | ✅ |

> 建议后端用 `require_roles(*roles)` 依赖实现；前端已按此矩阵做路由与菜单控制。

---

## 十三、前端对接方式

所有接口封装在 `src/api/` 目录，每个方法当前调用 `@/mock/api` 中的假实现，真实请求以注释形式保留：

```js
// src/api/product.js
export function getProducts(params) {
  // return request({ url: '/products', method: 'get', params })
  return mockGetProducts(params)
}
```

**启用真实接口步骤：**

1. 取消 `// return request(...)` 这一行的注释；
2. 删除（或注释）紧随其后的 `return mockXxx(...)` 行；
3. 确保后端已启动，且 `vite.config.js` 中 `/api` 代理指向后端地址（默认 `http://localhost:8000`）。

登录相关：若后端使用 FastAPI `OAuth2PasswordRequestForm`，`src/api/auth.js` 的 `login` 需改为表单提交：

```js
import request from './request'
export function login({ username, password }) {
  const form = new URLSearchParams()
  form.append('username', username)
  form.append('password', password)
  return request({ url: '/auth/token', method: 'post', data: form })
}
```

---

_文档版本：v1.0 · 与前端 `src/api/*` 及 `src/mock/data.js` 字段保持一致_
