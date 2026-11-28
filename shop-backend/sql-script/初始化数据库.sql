-- ============================================================================
-- 商城后台 · 智能客服系统 —— 数据库初始化脚本
-- 适用：PostgreSQL 14+ + pgvector
-- 编码：UTF-8
--
-- 使用前提：
--   1) 已安装 PostgreSQL，并已安装 pgvector 扩展（否则 CREATE EXTENSION vector 会报错）
--   2) 先创建数据库（本脚本不建库）：
--        createdb shop_db
--      或  psql -U postgres -c "CREATE DATABASE shop_db;"
--   3) 执行本脚本：
--        psql -U postgres -d shop_db -f sql-script/初始化数据库.sql
--
-- 特点：脚本可重复执行（CREATE ... IF NOT EXISTS + ON CONFLICT DO NOTHING）
--      注意：重复执行不会覆盖已存在的数据，只补齐缺失的表/索引/种子数据。
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 0. 依赖扩展
-- ---------------------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid()、crypt()（生成 bcrypt 密码）
CREATE EXTENSION IF NOT EXISTS vector;     -- pgvector：向量类型与相似度检索
CREATE EXTENSION IF NOT EXISTS pg_trgm;    -- 三元组索引：加速 ILIKE '%关键词%' 模糊搜索

-- ---------------------------------------------------------------------------
-- 1. 用户与认证
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(64)  NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role            VARCHAR(16)  NOT NULL DEFAULT 'agent'
                    CHECK (role IN ('agent', 'reviewer', 'admin')),
    display_name    VARCHAR(64),
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE users IS '后台登录用户（客服 / 审核员 / 管理员）';

CREATE TABLE IF NOT EXISTS refresh_tokens (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR(255) NOT NULL,
    revoked    BOOLEAN      NOT NULL DEFAULT FALSE,
    expires_at TIMESTAMPTZ  NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_hash ON refresh_tokens(token_hash);

-- ---------------------------------------------------------------------------
-- 2. 商品
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    product_id  VARCHAR(64) PRIMARY KEY,
    name        VARCHAR(255)  NOT NULL,
    sku         VARCHAR(64)   NOT NULL UNIQUE,
    price       NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (price >= 0),
    stock       INTEGER       NOT NULL DEFAULT 0 CHECK (stock >= 0),
    description TEXT,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE products IS '商品表：Agent search_product 工具的数据来源';

-- ---------------------------------------------------------------------------
-- 3. 订单
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    order_id        VARCHAR(64) PRIMARY KEY,
    user_id         UUID NOT NULL REFERENCES users(id),
    product_id      VARCHAR(64) NOT NULL REFERENCES products(product_id),
    amount          NUMERIC(12,2) NOT NULL CHECK (amount >= 0),
    delivery_status VARCHAR(16) NOT NULL DEFAULT 'unsigned'
                    CHECK (delivery_status IN ('unsigned', 'signed')),
    logistics_info  JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE orders IS '订单表：delivery_status 是退款校验核心字段（必须实时读取）';
COMMENT ON COLUMN orders.logistics_info IS '物流详情 JSON：{company, tracking_no, status, latest, updated_at}';

-- ---------------------------------------------------------------------------
-- 4. 评论
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS reviews (
    review_id  VARCHAR(64) PRIMARY KEY,
    product_id VARCHAR(64) NOT NULL REFERENCES products(product_id),
    user_id    VARCHAR(64) NOT NULL,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    content    TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE reviews IS '评论表：Agent get_reviews 工具的数据来源';

-- ---------------------------------------------------------------------------
-- 5. 知识库（RAG，pgvector）
--    分层：知识空间 -> 知识文档 -> 知识块(chunk) -> 向量(embedding)
--    说明：
--      * 文档层记录一次上传/录入的原始文件（PDF/DOCX/TXT）或手工文本；
--      * 文档解析后按 chunk 切分，chunk 才是检索与向量化的最小单位；
--      * 向量单独建表，便于切换/升级 embedding 模型、重算向量，
--        也让定时任务可以只扫 chunk 的 embedding_status 而不触碰向量大字段。
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS knowledge_spaces (
    id          VARCHAR(64) PRIMARY KEY,
    name        VARCHAR(128) NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE knowledge_spaces IS '知识空间：知识文档所属的集合/分类';

-- 知识文档：一次上传的文件或一次手工录入的文本
CREATE TABLE IF NOT EXISTS knowledge_documents (
    id                   VARCHAR(64) PRIMARY KEY,
    space_id             VARCHAR(64) REFERENCES knowledge_spaces(id) ON DELETE SET NULL,
    title                VARCHAR(255) NOT NULL,
    source               VARCHAR(512) NOT NULL,                 -- 原始文件名 / 来源描述
    source_type          VARCHAR(16) NOT NULL DEFAULT 'manual'
                         CHECK (source_type IN ('manual', 'txt', 'markdown', 'pdf', 'docx', 'unknown')),
    file_path            VARCHAR(1024),                         -- 上传文件落盘/对象存储路径
    file_size            BIGINT NOT NULL DEFAULT 0,
    file_hash            VARCHAR(64),                           -- 内容哈希，便于去重（可选）
    status               VARCHAR(16) NOT NULL DEFAULT 'ready'
                         CHECK (status IN ('pending', 'parsing', 'ready', 'failed')),
    chunk_count          INTEGER NOT NULL DEFAULT 0,            -- 由触发器维护
    embedded_chunk_count INTEGER NOT NULL DEFAULT 0,            -- 已向量化块数，由触发器维护
    error_message        TEXT,
    metadata             JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE knowledge_documents IS '知识文档：上传的 PDF/DOCX/TXT 或手工录入文本，切分后得到知识块';
COMMENT ON COLUMN knowledge_documents.source_type IS 'manual=手工录入；txt/markdown/pdf/docx=上传文件类型；unknown=解析前失败';
COMMENT ON COLUMN knowledge_documents.status IS 'pending/parsing=解析中；ready=已切分；failed=解析失败';
COMMENT ON COLUMN knowledge_documents.chunk_count IS '切分出的块数（触发器自动维护）';
COMMENT ON COLUMN knowledge_documents.embedded_chunk_count IS '已成功向量化的块数（触发器自动维护）';

-- 知识块：文档切分后的文本，是检索与向量化的最小单位
CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id               VARCHAR(64) PRIMARY KEY,
    document_id      VARCHAR(64) NOT NULL REFERENCES knowledge_documents(id) ON DELETE CASCADE,
    space_id         VARCHAR(64) REFERENCES knowledge_spaces(id) ON DELETE SET NULL,
    chunk_index      INTEGER NOT NULL,                          -- 块在文档中的顺序索引（从 0 开始）
    content          TEXT NOT NULL,
    char_count       INTEGER NOT NULL DEFAULT 0,
    token_count      INTEGER NOT NULL DEFAULT 0,
    source           VARCHAR(512),                              -- 冗余来源，召回时直接引用
    embedding_status VARCHAR(16) NOT NULL DEFAULT 'pending'
                     CHECK (embedding_status IN ('pending', 'processing', 'done', 'failed')),
    embedded_at      TIMESTAMPTZ,
    error_message    TEXT,
    metadata         JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (document_id, chunk_index)
);
COMMENT ON TABLE knowledge_chunks IS '知识块：文档按 chunk 切分后的文本，embedding 的输入单位';
COMMENT ON COLUMN knowledge_chunks.chunk_index IS '块在文档中的顺序索引，从 0 开始';
COMMENT ON COLUMN knowledge_chunks.embedding_status IS 'pending 待向量化 / processing 处理中 / done 已向量化 / failed 失败';

-- 向量表：与 chunk 分表，独立维护 embedding 模型/维度与重算
CREATE TABLE IF NOT EXISTS knowledge_embeddings (
    id         VARCHAR(64) PRIMARY KEY,
    chunk_id   VARCHAR(64) NOT NULL REFERENCES knowledge_chunks(id) ON DELETE CASCADE,
    model      VARCHAR(64) NOT NULL DEFAULT 'bge-m3',
    dim        INTEGER NOT NULL DEFAULT 1024,
    -- 维度必须与所选 embedding 模型一致：
    --   BAAI/bge-m3（dense）= 1024；bge-large-zh-v1.5 = 1024；m3e-base = 768；
    --   OpenAI text-embedding-3-small = 1536
    -- 若更换模型，请把下面的 1024 改成对应维度并重建本表。
    embedding  vector(1024) NOT NULL,
    search_vector tsvector,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_knowledge_embedding_chunk_model UNIQUE (chunk_id, model)
);
COMMENT ON TABLE knowledge_embeddings IS '知识块向量：由后端定时任务写入；一个 chunk 可对应多个模型的向量';
COMMENT ON COLUMN knowledge_embeddings.embedding IS '向量；由 chunk 向量化任务填充';
COMMENT ON COLUMN knowledge_embeddings.dim IS '向量维度，需与 embedding 模型一致';

-- ---------------------------------------------------------------------------
-- 6. 退款审核单 + 审计日志
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS refund_reviews (
    id                       VARCHAR(64) PRIMARY KEY,
    order_id                 VARCHAR(64) NOT NULL REFERENCES orders(order_id),
    user_id                  UUID NOT NULL REFERENCES users(id),
    amount                   NUMERIC(12,2) NOT NULL,
    reason                   TEXT,
    status                   VARCHAR(16) NOT NULL DEFAULT 'pending'
                             CHECK (status IN ('pending', 'pending_manual', 'approved', 'rejected')),
    risk_level               VARCHAR(16) NOT NULL DEFAULT 'normal'
                             CHECK (risk_level IN ('normal', 'high')),
    delivery_status_snapshot VARCHAR(16) NOT NULL,
    agent_session_id         VARCHAR(128),
    agent_reasoning          TEXT,
    review_remark            TEXT,
    created_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at              TIMESTAMPTZ,
    reviewer_id              UUID REFERENCES users(id)
);
COMMENT ON TABLE refund_reviews IS '退款审核单：Agent 仅创建，实际退款由人工工作台审批后执行';

CREATE TABLE IF NOT EXISTS refund_audit_logs (
    id                       BIGSERIAL PRIMARY KEY,
    session_id               VARCHAR(128),
    user_id                  UUID,
    order_id                 VARCHAR(64),
    delivery_status_snapshot VARCHAR(16),
    reason                   TEXT,
    action                   VARCHAR(32) NOT NULL DEFAULT 'create_review',
    created_at               TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
COMMENT ON TABLE refund_audit_logs IS '退款操作审计日志（需求 4.5.5：任何分支都要记录）';

-- ---------------------------------------------------------------------------
-- 7. 会话与消息（用于后台「会话记录」页；Agent 记忆另由 LangGraph checkpointer 负责）
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_sessions (
    session_id    VARCHAR(128) PRIMARY KEY,
    user_id       UUID NOT NULL REFERENCES users(id),
    title         VARCHAR(255),
    message_count INTEGER NOT NULL DEFAULT 0,
    last_message  TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         BIGSERIAL PRIMARY KEY,
    session_id VARCHAR(128) NOT NULL REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    role       VARCHAR(16) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------------------------------------------------------------------------
-- 8. 索引
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_orders_user_product ON orders(user_id, product_id);
CREATE INDEX IF NOT EXISTS idx_orders_status       ON orders(delivery_status);
CREATE INDEX IF NOT EXISTS idx_reviews_product     ON reviews(product_id);
CREATE INDEX IF NOT EXISTS idx_refund_status       ON refund_reviews(status);
CREATE INDEX IF NOT EXISTS idx_refund_order        ON refund_reviews(order_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_user  ON chat_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);

-- 商品名称模糊搜索（ILIKE '%关键词%'）
CREATE INDEX IF NOT EXISTS idx_products_name_trgm ON products USING gin (name gin_trgm_ops);

-- 知识库索引：文档/块按空间、状态过滤；内容做 trigram 模糊检索
CREATE INDEX IF NOT EXISTS idx_knowledge_documents_space   ON knowledge_documents(space_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_documents_status  ON knowledge_documents(status);
CREATE INDEX IF NOT EXISTS idx_knowledge_documents_created ON knowledge_documents(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_document   ON knowledge_chunks(document_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_space      ON knowledge_chunks(space_id);
-- 定时任务扫描待向量化块时走该部分索引，避免全表扫描
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_pending
    ON knowledge_chunks(created_at) WHERE embedding_status IN ('pending', 'failed');
CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_content_trgm
    ON knowledge_chunks USING gin (content gin_trgm_ops);

-- 向量索引（HNSW，余弦距离；空表也可创建）
CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_hnsw
    ON knowledge_embeddings USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_search_vector
    ON knowledge_embeddings USING gin (search_vector);

-- ---------------------------------------------------------------------------
-- 9. 触发器：自动维护 updated_at / 会话统计
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_products_updated_at ON products;
CREATE TRIGGER trg_products_updated_at
    BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_chat_sessions_updated_at ON chat_sessions;
CREATE TRIGGER trg_chat_sessions_updated_at
    BEFORE UPDATE ON chat_sessions
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 知识空间 / 文档 / 知识块自动维护 updated_at
DROP TRIGGER IF EXISTS trg_knowledge_spaces_updated_at ON knowledge_spaces;
CREATE TRIGGER trg_knowledge_spaces_updated_at
    BEFORE UPDATE ON knowledge_spaces
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_knowledge_documents_updated_at ON knowledge_documents;
CREATE TRIGGER trg_knowledge_documents_updated_at
    BEFORE UPDATE ON knowledge_documents
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_knowledge_chunks_updated_at ON knowledge_chunks;
CREATE TRIGGER trg_knowledge_chunks_updated_at
    BEFORE UPDATE ON knowledge_chunks
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_knowledge_embeddings_updated_at ON knowledge_embeddings;
CREATE TRIGGER trg_knowledge_embeddings_updated_at
    BEFORE UPDATE ON knowledge_embeddings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- 知识块增删改后，自动刷新所属文档的 chunk_count / embedded_chunk_count
CREATE OR REPLACE FUNCTION refresh_document_chunk_counts()
RETURNS TRIGGER AS $$
DECLARE
    v_document_id VARCHAR(64);
BEGIN
    v_document_id := COALESCE(NEW.document_id, OLD.document_id);
    UPDATE knowledge_documents
    SET chunk_count = (
            SELECT COUNT(*) FROM knowledge_chunks WHERE document_id = v_document_id
        ),
        embedded_chunk_count = (
            SELECT COUNT(*) FROM knowledge_chunks
            WHERE document_id = v_document_id AND embedding_status = 'done'
        )
    WHERE id = v_document_id;
    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_knowledge_chunks_count ON knowledge_chunks;
CREATE TRIGGER trg_knowledge_chunks_count
    AFTER INSERT OR DELETE OR UPDATE OF embedding_status ON knowledge_chunks
    FOR EACH ROW EXECUTE FUNCTION refresh_document_chunk_counts();

-- 插入新消息后，自动刷新会话的消息数 / 最后一条消息 / 更新时间
CREATE OR REPLACE FUNCTION refresh_session_on_message()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE chat_sessions
    SET message_count = (SELECT COUNT(*) FROM chat_messages WHERE session_id = NEW.session_id),
        last_message  = NEW.content,
        updated_at    = NOW()
    WHERE session_id = NEW.session_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_chat_messages_after_insert ON chat_messages;
CREATE TRIGGER trg_chat_messages_after_insert
    AFTER INSERT ON chat_messages
    FOR EACH ROW EXECUTE FUNCTION refresh_session_on_message();

-- ============================================================================
-- 10. 种子数据（演示用）
-- ============================================================================
-- 演示账号（密码用 pgcrypto 的 bcrypt 生成，passlib 可直接校验）
--   admin    / admin123   角色 admin
--   kefu     / kefu123    角色 agent
--   reviewer / review123  角色 reviewer
INSERT INTO users (id, username, hashed_password, role, display_name, is_active)
VALUES
    ('11111111-1111-1111-1111-111111111111', 'admin',
     crypt('admin123', gen_salt('bf')), 'admin', '系统管理员', TRUE),
    ('22222222-2222-2222-2222-222222222222', 'kefu',
     crypt('kefu123', gen_salt('bf')), 'agent', '客服·小美', TRUE),
    ('33333333-3333-3333-3333-333333333333', 'reviewer',
     crypt('review123', gen_salt('bf')), 'reviewer', '审核员·老王', TRUE)
ON CONFLICT (username) DO NOTHING;

-- 商品
INSERT INTO products (product_id, name, sku, price, stock, description) VALUES
    ('P1001', 'AirPods Pro 2 蓝牙耳机', 'SKU-EP-001',   1899.00, 120, '主动降噪，空间音频，USB-C 充电盒，续航 30 小时。'),
    ('P1002', 'Nike Air Zoom 跑步鞋',  'SKU-SHOE-002',  899.00,  60, '轻量缓震，透气网面，适合日常与长距离跑步。'),
    ('P1003', '小米手环 8',            'SKU-WB-003',    249.00, 300, '1.62 英寸 AMOLED 屏，150+ 运动模式，续航 16 天。'),
    ('P1004', '华为 Mate 60 Pro',      'SKU-PH-004',   6999.00,  30, '卫星通话，超可靠玄武架构，昆仑玻璃。'),
    ('P1005', '戴森吹风机 HD15',       'SKU-HD-005',   2999.00,  15, '高速数码马达，智能温控，多风嘴套装。'),
    ('P1006', '蓝牙音箱 Mini',         'SKU-SPK-006',   199.00, 200, '便携防水，360° 环绕音效，续航 12 小时。')
ON CONFLICT (product_id) DO NOTHING;

-- 订单（user_id 对应上面的 kefu / admin 账号，便于登录后 Agent 能查到自己的订单）
INSERT INTO orders (order_id, user_id, product_id, amount, delivery_status, logistics_info, created_at) VALUES
    ('ORD-20261101-0001', '22222222-2222-2222-2222-222222222222', 'P1001', 1899.00, 'signed',
     '{"company":"顺丰速运","tracking_no":"SF1029384756","status":"已签收","latest":"快件已由本人签收，签收时间 11-03 14:22","updated_at":"2026-11-03T14:22:00Z"}'::jsonb,
     '2026-11-01T10:12:00Z'),
    ('ORD-20261105-0002', '22222222-2222-2222-2222-222222222222', 'P1002', 899.00, 'unsigned',
     '{"company":"京东物流","tracking_no":"JD9988776655","status":"运输中","latest":"包裹已到达【杭州转运中心】，正在派送","updated_at":"2026-11-06T08:30:00Z"}'::jsonb,
     '2026-11-05T16:40:00Z'),
    ('ORD-20261108-0003', '22222222-2222-2222-2222-222222222222', 'P1003', 249.00, 'unsigned',
     '{"company":"中通快递","tracking_no":"ZT5566778899","status":"已揽收","latest":"快件已从【深圳南山仓】发出","updated_at":"2026-11-08T20:05:00Z"}'::jsonb,
     '2026-11-08T09:15:00Z'),
    ('ORD-20261110-0004', '11111111-1111-1111-1111-111111111111', 'P1004', 6999.00, 'unsigned',
     '{"company":"顺丰速运","tracking_no":"SF2233445566","status":"运输中","latest":"快件已到达【上海转运中心】","updated_at":"2026-11-11T11:00:00Z"}'::jsonb,
     '2026-11-10T13:20:00Z'),
    ('ORD-20261112-0005', '11111111-1111-1111-1111-111111111111', 'P1005', 2999.00, 'signed',
     '{"company":"京东物流","tracking_no":"JD1122334455","status":"已签收","latest":"快件已放至【丰巢柜】，请及时取件","updated_at":"2026-11-13T18:45:00Z"}'::jsonb,
     '2026-11-12T08:00:00Z'),
    ('ORD-20261115-0006', '22222222-2222-2222-2222-222222222222', 'P1006', 199.00, 'unsigned',
     '{"company":"圆通速递","tracking_no":"YT7788990011","status":"派送中","latest":"快递员正在派送，请保持电话畅通","updated_at":"2026-11-16T09:10:00Z"}'::jsonb,
     '2026-11-15T19:30:00Z')
ON CONFLICT (order_id) DO NOTHING;

-- 评论
INSERT INTO reviews (review_id, product_id, user_id, rating, content, created_at) VALUES
    ('R-0001', 'P1001', 'cust-1001', 5, '降噪效果非常棒，地铁上几乎听不到噪音，佩戴也舒服。', '2026-11-04T10:00:00Z'),
    ('R-0002', 'P1001', 'cust-1002', 4, '音质不错，就是价格有点小贵，续航满意。', '2026-11-05T12:30:00Z'),
    ('R-0003', 'P1001', 'cust-1003', 2, '连接偶尔会断连，希望后续固件能优化。', '2026-11-06T09:10:00Z'),
    ('R-0004', 'P1002', 'cust-1004', 5, '鞋子很轻，跑步脚感很好，码数标准。', '2026-11-07T15:20:00Z'),
    ('R-0005', 'P1003', 'cust-1005', 4, '性价比高，续航确实持久，屏幕也清晰。', '2026-11-09T08:00:00Z'),
    ('R-0006', 'P1006', 'cust-1006', 5, '小音箱音质超出预期，户外用很方便。', '2026-11-10T18:40:00Z')
ON CONFLICT (review_id) DO NOTHING;

-- 知识空间种子（文档上传到哪个集合下；知识库页面的所属空间下拉框即来自本表）
INSERT INTO knowledge_spaces (id, name, description) VALUES
    ('KS-0001', '退款', '退款政策与流程'),
    ('KS-0002', '物流', '物流时效与配送说明'),
    ('KS-0003', '商品', '商品 FAQ 与使用说明')
ON CONFLICT (name) DO NOTHING;

-- 知识文档（演示用；真实数据由上传接口写入）。embedding 由后端定时任务填充。
INSERT INTO knowledge_documents
    (id, space_id, title, source, source_type, status, chunk_count, embedded_chunk_count, metadata)
VALUES
    ('DOC-0001', 'KS-0001', '退款政策',   '退款政策.md',     'txt', 'ready', 0, 0, '{"category":"退款"}'::jsonb),
    ('DOC-0002', 'KS-0002', '物流时效说明', '物流时效说明.md', 'txt', 'ready', 0, 0, '{"category":"物流"}'::jsonb),
    ('DOC-0003', 'KS-0003', '商品FAQ',     '商品FAQ.md',      'txt', 'ready', 0, 0, '{"category":"商品"}'::jsonb)
ON CONFLICT (id) DO NOTHING;

-- 知识块（embedding 先留空，由后端 embedding 流程填充；状态 pending 等待定时任务向量化）
INSERT INTO knowledge_chunks
    (id, document_id, space_id, chunk_index, content, char_count, token_count, source, embedding_status)
VALUES
    ('C-0001', 'DOC-0001', 'KS-0001', 0, '退款政策：商品在未签收状态下可申请无理由退款；已签收商品需在签收后 7 天内联系人工客服申请，且需保证商品不影响二次销售。', 0, 0, '退款政策.md', 'pending'),
    ('C-0002', 'DOC-0001', 'KS-0001', 1, '退款到账：审核通过后，原路退回，微信/支付宝一般 1-3 个工作日到账，银行卡 3-7 个工作日到账。', 0, 0, '退款政策.md', 'pending'),
    ('C-0003', 'DOC-0002', 'KS-0002', 0, '物流时效：现货商品下单后 48 小时内发出；江浙沪皖一般 1-2 天送达，其他地区 3-5 天送达；偏远地区可能延迟。', 0, 0, '物流时效说明.md', 'pending'),
    ('C-0004', 'DOC-0003', 'KS-0003', 0, '商品 FAQ：蓝牙耳机支持单耳使用与双设备连接；首次配对请长按充电盒按钮 3 秒进入配对模式。', 0, 0, '商品FAQ.md', 'pending')
ON CONFLICT (document_id, chunk_index) DO NOTHING;

-- 退款审核单
INSERT INTO refund_reviews
    (id, order_id, user_id, amount, reason, status, risk_level,
     delivery_status_snapshot, agent_session_id, agent_reasoning,
     created_at, reviewed_at, reviewer_id)
VALUES
    ('RF-20261116-0001', 'ORD-20261105-0002', '22222222-2222-2222-2222-222222222222', 899.00,
     '还没收到货，临时不需要了，申请退款', 'pending', 'normal', 'unsigned', 'sess-demo-0001',
     '用户反馈未签收，Agent 校验订单状态为 unsigned，金额 899 元低于 500 元阈值，自动创建普通审核单。',
     '2026-11-16T10:20:00Z', NULL, NULL),
    ('RF-20261116-0002', 'ORD-20261110-0004', '11111111-1111-1111-1111-111111111111', 6999.00,
     '手机还没到，先退了', 'pending_manual', 'high', 'unsigned', 'sess-demo-0002',
     '用户申请退款，订单未签收，但金额 6999 元超过 500 元阈值，标记为高风险转人工审核。',
     '2026-11-16T11:05:00Z', NULL, NULL),
    ('RF-20261114-0003', 'ORD-20261108-0003', '22222222-2222-2222-2222-222222222222', 249.00,
     '买错了型号', 'approved', 'normal', 'unsigned', 'sess-demo-0003',
     '订单未签收，金额低于阈值，审核通过并执行退款。',
     '2026-11-14T09:00:00Z', '2026-11-14T09:40:00Z', '33333333-3333-3333-3333-333333333333'),
    ('RF-20261113-0004', 'ORD-20261101-0001', '22222222-2222-2222-2222-222222222222', 1899.00,
     '收到后不想要了', 'rejected', 'normal', 'signed', 'sess-demo-0004',
     '订单已签收，不符合未签收退款条件，审核拒绝。',
     '2026-11-13T16:20:00Z', '2026-11-13T17:00:00Z', '33333333-3333-3333-3333-333333333333')
ON CONFLICT (id) DO NOTHING;

-- 退款审计日志（示例）
INSERT INTO refund_audit_logs (session_id, user_id, order_id, delivery_status_snapshot, reason, action, created_at) VALUES
    ('sess-demo-0001', '22222222-2222-2222-2222-222222222222', 'ORD-20261105-0002', 'unsigned', '还没收到货，临时不需要了，申请退款', 'create_review', '2026-11-16T10:20:00Z'),
    ('sess-demo-0002', '11111111-1111-1111-1111-111111111111', 'ORD-20261110-0004', 'unsigned', '手机还没到，先退了', 'create_review', '2026-11-16T11:05:00Z');

-- 会话
INSERT INTO chat_sessions (session_id, user_id, title, message_count, last_message, created_at, updated_at) VALUES
    ('sess-demo-0001', '22222222-2222-2222-2222-222222222222', '关于 Nike 跑步鞋退款', 0, NULL, '2026-11-16T10:15:00Z', '2026-11-16T10:20:00Z'),
    ('sess-demo-0002', '11111111-1111-1111-1111-111111111111', '华为手机退款咨询', 0, NULL, '2026-11-16T11:00:00Z', '2026-11-16T11:05:00Z'),
    ('sess-demo-0003', '22222222-2222-2222-2222-222222222222', '小米手环买错型号', 0, NULL, '2026-11-14T08:55:00Z', '2026-11-14T09:00:00Z')
ON CONFLICT (session_id) DO NOTHING;

-- 会话消息（用 DO 块做幂等：仅当该会话还没有消息时才插入）
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM chat_messages WHERE session_id = 'sess-demo-0001') THEN
        INSERT INTO chat_messages (session_id, role, content, created_at) VALUES
            ('sess-demo-0001', 'user', '帮我找一下那个跑步鞋', '2026-11-16T10:15:00Z'),
            ('sess-demo-0001', 'assistant', E'为你找到：\n· [P1002] Nike Air Zoom 跑步鞋 · ¥899\n需要我帮你查物流或评价吗？', '2026-11-16T10:15:10Z'),
            ('sess-demo-0001', 'user', '还没收到，帮我退款', '2026-11-16T10:19:50Z'),
            ('sess-demo-0001', 'assistant', '退款审核已提交，审核单号 RF-20261116-0001，预计2小时内处理。', '2026-11-16T10:20:00Z');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM chat_messages WHERE session_id = 'sess-demo-0002') THEN
        INSERT INTO chat_messages (session_id, role, content, created_at) VALUES
            ('sess-demo-0002', 'user', '手机还没到，先退了', '2026-11-16T11:00:00Z'),
            ('sess-demo-0002', 'assistant', '退款金额较高，已转人工审核，审核单号 RF-20261116-0002，预计24小时内处理。', '2026-11-16T11:05:00Z');
    END IF;

    IF NOT EXISTS (SELECT 1 FROM chat_messages WHERE session_id = 'sess-demo-0003') THEN
        INSERT INTO chat_messages (session_id, role, content, created_at) VALUES
            ('sess-demo-0003', 'user', '买错了型号，想退款', '2026-11-14T08:55:00Z'),
            ('sess-demo-0003', 'assistant', '退款审核已提交，审核单号 RF-20261114-0003，预计2小时内处理。', '2026-11-14T09:00:00Z');
    END IF;
END $$;

-- ============================================================================
-- 11. 自检（可选，取消注释运行）
-- ============================================================================
-- SELECT 'users' AS tbl, COUNT(*) FROM users
-- UNION ALL SELECT 'products', COUNT(*) FROM products
-- UNION ALL SELECT 'orders', COUNT(*) FROM orders
-- UNION ALL SELECT 'reviews', COUNT(*) FROM reviews
-- UNION ALL SELECT 'knowledge_documents', COUNT(*) FROM knowledge_documents
-- UNION ALL SELECT 'knowledge_chunks', COUNT(*) FROM knowledge_chunks
-- UNION ALL SELECT 'knowledge_embeddings', COUNT(*) FROM knowledge_embeddings
-- UNION ALL SELECT 'refund_reviews', COUNT(*) FROM refund_reviews
-- UNION ALL SELECT 'chat_sessions', COUNT(*) FROM chat_sessions
-- UNION ALL SELECT 'chat_messages', COUNT(*) FROM chat_messages;

-- SELECT username, role, is_active FROM users ORDER BY username;
