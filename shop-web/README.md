# 商城后台 · 智能客服系统（前端）

基于 **Vue 3 + Vite + Element Plus + Pinia + Vue Router** 的商城后台管理前端，覆盖需求文档中的：

- 登录与角色权限（agent 客服 / reviewer 审核员 / admin 管理员）
- 智能客服对话（商品搜索、订单物流、评论、退款、RAG 知识问答）
- 退款审核工作台（通过 / 拒绝 / 查看 Agent 依据与会话）
- 会话记录、商品 / 订单 / 评论管理、知识库、用户权限

> 当前所有数据均为 **Mock 假数据**，接口请求已封装完成，真实后端就绪后「取消注释」即可切换。

---

## 快速开始

```bash
cd shop-web
npm install
npm run dev
```

浏览器打开终端提示的地址（默认 http://localhost:5173）。

### 演示账号

| 角色 | 用户名 | 密码 | 可访问 |
|---|---|---|---|
| 管理员 admin | `admin` | `admin123` | 全部 |
| 客服 agent | `kefu` | `kefu123` | 控制台、智能客服、商品/订单/评论 |
| 审核员 reviewer | `reviewer` | `review123` | 控制台、退款审核、会话记录 |

登录页可点击演示账号一键填充。

---

## 目录结构

```
shop-web/
├── index.html
├── vite.config.js          # /api 代理到 http://localhost:8000
├── .env                    # VITE_API_BASE_URL
├── docs/
│   └── API.md              # 后端接口文档（字段 / 请求 / 响应 / 权限）
└── src/
    ├── main.js
    ├── App.vue
    ├── router/index.js     # 路由 + 角色守卫
    ├── stores/auth.js      # 登录态、用户信息、角色
    ├── api/                # 接口封装（真实请求已注释，默认走 mock）
    │   ├── request.js      # axios 实例 + JWT 拦截器 + 错误处理
    │   ├── auth.js
    │   ├── chat.js
    │   ├── product.js
    │   ├── order.js
    │   ├── review.js
    │   ├── knowledge.js
    │   ├── refund.js
    │   ├── session.js
    │   └── user.js
    ├── mock/               # 假数据与 mock 实现
    │   ├── data.js
    │   └── api.js
    ├── layout/AdminLayout.vue
    ├── views/
    │   ├── Login.vue
    │   ├── Dashboard.vue
    │   ├── Chat.vue
    │   ├── RefundReviews.vue
    │   ├── Sessions.vue
    │   ├── Products.vue
    │   ├── Orders.vue
    │   ├── Reviews.vue
    │   ├── Knowledge.vue
    │   └── Users.vue
    └── styles/global.css
```

---

## 从 Mock 切换到真实后端

每个接口函数都采用如下写法（以商品列表为例，`src/api/product.js`）：

```js
export function getProducts(params) {
  // return request({ url: '/products', method: 'get', params })
  return mockGetProducts(params)
}
```

**切换步骤：**

1. 取消 `// return request(...)` 这一行的注释；
2. 删除或注释紧随其后的 `return mockXxx(...)` 行；
3. 启动后端（默认 `http://localhost:8000`），`vite.config.js` 已配置 `/api` 代理；
4. 如需修改后端地址，改 `vite.config.js` 的 `server.proxy['/api'].target`。

> 详细接口字段见 [docs/API.md](./docs/API.md)。

### 注意：登录接口的提交格式

FastAPI 的 `OAuth2PasswordRequestForm` 需要表单提交，真实对接时把 `src/api/auth.js` 的 `login` 改为：

```js
export function login({ username, password }) {
  const form = new URLSearchParams()
  form.append('username', username)
  form.append('password', password)
  return request({ url: '/auth/token', method: 'post', data: form })
}
```

Mock 中登录会直接返回 `{ access_token, refresh_token, token_type, user }`，与后端响应保持一致。

---

## 功能说明

- **角色路由守卫**：`router/index.js` 中按 `meta.roles` 拦截，越权自动跳转到该角色首页。
- **退款工作台**：按状态分页筛选；通过/拒绝会调用审核接口；详情抽屉展示 `agent_reasoning`、`delivery_status_snapshot` 并拉取关联会话消息。
- **智能客服**：多轮对话，展示 RAG 引用来源、退款审核单卡片；Mock 会根据关键词模拟搜索/物流/评价/退款/政策等意图，并在退款时向审核列表写入新单（刷新后重置）。
- **请求拦截器**：自动附带 `Authorization: Bearer <token>`，401 自动清理登录态并跳转登录页。

---

## 构建

```bash
npm run build      # 产物输出到 dist/
npm run preview    # 本地预览构建产物
```

---

_技术栈：Vue 3.5 / Vite 5 / Element Plus 2.8 / Pinia 2 / Vue Router 4 / Axios 1_
