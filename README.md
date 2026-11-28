# 商城后台 · 智能客服系统

基于 **LangChain / LangGraph Agent** 的商城智能客服系统：后端用 FastAPI 提供接口与工具化的客服 Agent，前端用 Vue 3 + Element Plus 提供对话与后台管理界面。客服 Agent 能自主调用工具完成**商品检索、订单物流查询、评价查询、退款受理、店铺政策问答（RAG）**等任务。

---

## 功能特性

- **Agent 自主工具调用**：一句话即可触发多步工具链（如「鞋子到哪了」→ 先 `search_product` 定位 `product_id`，再 `get_order` 查物流），参数由模型自动填充与串联。
- **多轮会话记忆**：基于 LangGraph `AsyncPostgresSaver` 的 checkpointer，按 `user_id/session_id` 记住上下文。
- **商品候选与选择**：多结果时列出候选并回传 `selected_product_id`，确定性地继续后续操作，避免重复搜索。
- **退款护栏**：`create_refund_review` 内部校验必须先定位到 `order_id`，缺信息会追问，不臆造。
- **RAG 知识库**：本地 `BGE-M3` 向量 + `pgvector` + 全文检索，回答退款政策、配送、店铺规则等。
- **后台管理**：商品 / 订单 / 评价 / 退款审核 / 知识库 / 会话记录 / 用户 管理。

---

## 技术栈

### 后端（`shop-backend`）

| 类别 | 选型 |
| --- | --- |
| Web 框架 | FastAPI + Uvicorn |
| 数据库 | PostgreSQL + asyncpg / psycopg |
| ORM | SQLAlchemy 2.x（异步） |
| Agent / 工作流 | LangChain + LangGraph（`create_agent`） |
| LLM | DeepSeek（OpenAI 兼容协议） |
| 会话记忆 | `langgraph-checkpoint-postgres`（`AsyncPostgresSaver`） |
| 向量检索 | `pgvector` + 本地 `BAAI/bge-m3`（sentence-transformers） |
| 认证 | JWT（python-jose）+ bcrypt |
| 包管理 | uv（`requirements.txt`） |

### 前端（`shop-web`）

| 类别 | 选型 |
| --- | --- |
| 框架 | Vue 3（`<script setup>`） |
| 构建 | Vite 5 |
| UI | Element Plus |
| 状态 / 路由 | Pinia + Vue Router |
| 请求 | Axios |

---

## 系统架构

```text
┌────────────┐    /api (代理)     ┌───────────────────────────┐
│  shop-web  │ ─────────────────▶ │        shop-backend        │
│ Vue + Vite │   http://:8000     │  FastAPI (/api/*)          │
└────────────┘                    │    └─ SessionService        │
                                   │         └─ ChatModelHandler │
                                   │              └─ LangGraph   │
                                   │                 create_agent│
                                   │                   ├─ tools  │
                                   │                   └─ checkpointer
                                   └───────────┬───────────────┘
                                               │
                              ┌────────────────┼─────────────────┐
                              ▼                ▼                 ▼
                       PostgreSQL          pgvector            DeepSeek
                    (业务表 + 会话摘要)   (知识库向量)          (LLM)
```

**Agent 工具链**（`shop-backend/src/handler/tools.py`）：

| 工具 | 作用 |
| --- | --- |
| `search_product(keyword)` | 按名称/品类检索商品，返回 `product_id / name / price / stock` |
| `get_order(product_id)` | 查订单与物流（`delivery_status` 以实时返回为准） |
| `get_reviews(product_id)` | 查商品评价 |
| `create_refund_review(order_id, reason)` | 发起退款审核（缺 `order_id` 会拒绝并追问） |
| `retrieve_knowledge(query)` | RAG 检索店铺政策/规则，只依据片段作答 |

---

## 目录结构

```text
langchain_coding/
├── shop-backend/               # 后端（FastAPI + LangGraph Agent）
│   ├── server.py               # 启动入口（uvicorn，默认 :8000）
│   ├── requirements.txt
│   ├── Makefile                # install / serve-dev / lint / test ...
│   ├── sql-script/
│   │   └── 初始化数据库.sql     # 建表 + 种子数据 + pgvector
│   ├── scripts/                # init_db / embed_chunks / backfill 等脚本
│   └── src/
│       ├── main.py             # FastAPI app + lifespan（checkpointer / embedding worker）
│       ├── api/v1/             # auth, chat, sessions, products, orders, reviews, refunds, knowledge...
│       ├── services/           # 业务服务层（SessionService / OrderService ...）
│       ├── dao/                # 数据访问层（SessionDao / OrderDao ...）
│       ├── models/             # SQLAlchemy 模型
│       ├── dto/                # Pydantic DTO
│       ├── handler/            # agent_factory / tools / prompt_template / llm_factory / chat_model_handler
│       ├── job/                # embed_chunks（后台向量化 worker）
│       ├── db/                 # pg_db / checkpointer / embeddings_schema
│       └── config/setting.py   # pydantic-settings 读取 .env
└── shop-web/                   # 前端（Vue 3 + Vite + Element Plus）
    ├── vite.config.js          # :5173，/api 代理到 :8000
    └── src/
        ├── api/                # axios 接口封装
        ├── views/              # Chat / Sessions / Products / Orders / Reviews / RefundReviews / Knowledge / Users / Dashboard
        ├── router/ stores/ layout/ mock/
        └── main.js
```

---

## 快速开始

### 环境要求

- Python **3.11 / 3.12**（避免 3.13 下部分依赖兼容问题）
- [uv](https://docs.astral.sh/uv/)（后端包管理）
- Node.js **18+**（前端）
- PostgreSQL **14+**，并安装 `pgvector` 扩展
- 一个可用的 DeepSeek（或 OpenAI 兼容）API Key

### 1. 初始化数据库

```bash
# 创建数据库（示例）
createdb shop_db
# 在库中启用向量扩展后，执行初始化脚本
psql -d shop_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
psql -d shop_db -f shop-backend/sql-script/初始化数据库.sql
```

> 脚本包含业务表（商品/订单/评价/退款/会话等）与种子数据；LangGraph checkpointer 所需表由应用启动时 `AsyncPostgresSaver.setup()` 自动创建。

### 2. 启动后端

```bash
cd shop-backend

# 安装依赖
uv pip install -r requirements.txt

# 准备环境变量（参考下方「环境变量」）
# 手动创建 .env 并填入 DATABASE_URL / LLM 配置 / JWT_SECRET 等

# 开发模式启动（默认 http://localhost:8000）
make serve-dev
# 等价于： uv run server.py --reload
```

启动后：

- 接口文档：<http://localhost:8000/docs>
- 健康检查：`GET /`

首次启动会自动：初始化 checkpointer、拉起后台向量化 worker（加载 `BAAI/bge-m3`，首次会下载模型，耗时较长）。

### 3. 启动前端

```bash
cd shop-web
npm install
npm run dev      # http://localhost:5173
```

前端通过 Vite 代理把 `/api/*` 转发到 `http://localhost:8000`（见 `shop-web/vite.config.js`）。

---

## 环境变量

后端通过 `pydantic-settings` 从 `shop-backend/.env` 读取（大小写不敏感）。常用项：

| 变量 | 说明 | 示例 |
| --- | --- | --- |
| `APP_ENV` | 运行环境 | `development` |
| `DATABASE_URL` | 异步数据库连接（asyncpg） | `postgresql+asyncpg://postgres:postgres@localhost:5432/shop_db` |
| `LLM_API_KEY` / `DEEPSEEK_API_KEY` | LLM 密钥（二选一，后者兼容旧命名） | `sk-xxxx` |
| `LLM_BASE_URL` | LLM 网关 | `https://api.deepseek.com` |
| `LLM_MODEL` | 模型名 | `deepseek-chat` |
| `LLM_TEMPERATURE` | 采样温度 | `0.5` |
| `EMBEDDING_MODEL` | 向量模型 | `BAAI/bge-m3` |
| `EMBEDDING_DEVICE` | 推理设备 | `cpu` / `cuda` / `mps` |
| `EMBEDDING_DIM` | 向量维度（须与表一致） | `1024` |
| `JWT_SECRET` | JWT 签名密钥 | `change-me` |
| `JWT_EXPIRE_MINUTES` | Token 有效期（分钟） | `10080` |

示例 `.env`（**请勿提交真实密钥**）：

```dotenv
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/shop_db
LLM_API_KEY=sk-your-key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
EMBEDDING_MODEL=BAAI/bge-m3
EMBEDDING_DEVICE=cpu
EMBEDDING_DIM=1024
JWT_SECRET=please-change-this
```

> `.env` 已被 `.gitignore` 排除，切勿提交到仓库。

---

## API 概览（前缀 `/api`）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/login` | 登录，签发 JWT |
| GET | `/auth/me` | 当前登录用户 |
| POST | `/chat/send-message` | 智能客服对话（核心接口） |
| GET | `/chat/history` | 读取某会话历史（`user_id`、`session_id`） |
| POST | `/chat/clear-history` | 清空某会话历史 |
| GET | `/sessions/all` | 会话列表 |
| GET | `/sessions/{session_id}/messages` | 会话消息 |
| GET/POST | `/products` 等 | 商品、订单、评价、退款、知识库等管理接口 |

### 对话接口示例

请求 `POST /api/chat/send-message`：

```json
{
  "messages": "帮我找一下蓝牙耳机",
  "user_id": "11111111-1111-1111-1111-111111111111",
  "session_id": "sess-demo-0001",
  "selected_product_id": null
}
```

响应（`data` 部分）：

```json
{
  "reply": "帮你找到 1 款蓝牙耳机：...",
  "session_id": "sess-demo-0001",
  "candidates": [
    { "product_id": "P1001", "name": "Mac AirPods Pro 2 蓝牙耳机", "price": 1899.0, "stock": 120 }
  ]
}
```

用户从候选中选定后，再带 `selected_product_id` 发送下一句即可确定性地继续（Agent 会直接使用该 `product_id`，不再重新搜索）。

---

## 智能客服工作流要点

- **入口**：`SessionService.send_message` → `ChatModelHandler.get_llm_response` → LangGraph `create_agent`。
- **记忆**：`thread_id = "{user_id}/{session_id}"`，由 checkpointer 持久化。
- **已选商品注入**：若请求带 `selected_product_id`，会以 `[已选商品 product_id=XXX]` 标记拼入消息，并配合 `SYSTEM_PROMPT` 规则，让 Agent 直接使用该 id。
- **会话摘要**：每轮结束后维护 `chat_sessions`（`message_count`、`last_message`、`title`）。
- **护栏**：敏感写操作（退款）在工具内部校验 `order_id`，缺信息先追问，不臆造。

---

## 常用命令

```bash
# 后端
cd shop-backend
make install      # 安装依赖
make serve-dev    # 开发启动（自动重载）
make lint         # black 检查
make format       # black 格式化
make test         # pytest

# 前端
cd shop-web
npm run dev       # 开发
npm run build     # 生产构建
npm run preview   # 预览构建产物
```

---

## 相关文档

- `shop-backend/需求文档.md` —— 需求与功能说明
- `shop-backend/开发步骤.md` —— 环境与开发步骤
- 接口文档：启动后端后访问 `/docs`

---

## 注意事项

- 本项目默认使用本地 `BAAI/bge-m3` 做向量化，**首次启动会下载模型**（约数百 MB），请保证网络与磁盘空间；无 GPU 时用 `EMBEDDING_DEVICE=cpu`。
- `.env`、`.venv`、`node_modules`、`dist` 等已在 `.gitignore` 中排除，**切勿提交密钥或依赖目录**。
- 生产环境请务必替换 `JWT_SECRET`、收紧 CORS（`src/main.py` 当前为开发用 `allow_origins=["*"]`），并配置 HTTPS。

---

## License

仅供学习与内部使用；如需开源请补充相应 LICENSE。
