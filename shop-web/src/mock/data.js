/**
 * 假数据仓库（仅用于前端演示）。
 * 所有 mock 接口都读写这里的数组，刷新页面后恢复初始状态。
 * 后端就绪后，本文件可整体保留或删除。
 */

export const nowISO = () => new Date().toISOString()

export const uid = (prefix = 'id') =>
  `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`

// ============ 用户（登录账号，password 字段仅用于 mock 校验） ============
export const users = [
  {
    id: 'u-admin-0001',
    username: 'admin',
    password: 'admin123',
    role: 'admin',
    display_name: '系统管理员',
    is_active: true,
    created_at: '2026-01-05T09:00:00.000Z'
  },
  {
    id: 'u-agent-0001',
    username: 'kefu',
    password: 'kefu123',
    role: 'agent',
    display_name: '客服·小美',
    is_active: true,
    created_at: '2026-02-11T09:00:00.000Z'
  },
  {
    id: 'u-review-0001',
    username: 'reviewer',
    password: 'review123',
    role: 'reviewer',
    display_name: '审核员·老王',
    is_active: true,
    created_at: '2026-03-02T09:00:00.000Z'
  }
]

// ============ 商品 ============
export const products = [
  {
    product_id: 'P1001',
    name: 'AirPods Pro 2 蓝牙耳机',
    sku: 'SKU-EP-001',
    price: 1899.0,
    stock: 120,
    description: '主动降噪，空间音频，USB-C 充电盒，续航 30 小时。'
  },
  {
    product_id: 'P1002',
    name: 'Nike Air Zoom 跑步鞋',
    sku: 'SKU-SHOE-002',
    price: 899.0,
    stock: 60,
    description: '轻量缓震，透气网面，适合日常与长距离跑步。'
  },
  {
    product_id: 'P1003',
    name: '小米手环 8',
    sku: 'SKU-WB-003',
    price: 249.0,
    stock: 300,
    description: '1.62 英寸 AMOLED 屏，150+ 运动模式，续航 16 天。'
  },
  {
    product_id: 'P1004',
    name: '华为 Mate 60 Pro',
    sku: 'SKU-PH-004',
    price: 6999.0,
    stock: 30,
    description: '卫星通话，超可靠玄武架构，昆仑玻璃。'
  },
  {
    product_id: 'P1005',
    name: '戴森吹风机 HD15',
    sku: 'SKU-HD-005',
    price: 2999.0,
    stock: 15,
    description: '高速数码马达，智能温控，多风嘴套装。'
  },
  {
    product_id: 'P1006',
    name: '蓝牙音箱 Mini',
    sku: 'SKU-SPK-006',
    price: 199.0,
    stock: 200,
    description: '便携防水，360° 环绕音效，续航 12 小时。'
  }
]

// ============ 订单 ============
export const orders = [
  {
    order_id: 'ORD-20261101-0001',
    user_id: 'u-agent-0001',
    product_id: 'P1001',
    amount: 1899.0,
    delivery_status: 'signed',
    logistics_info: {
      company: '顺丰速运',
      tracking_no: 'SF1029384756',
      status: '已签收',
      latest: '快件已由本人签收，签收时间 11-03 14:22',
      updated_at: '2026-11-03T14:22:00.000Z'
    },
    created_at: '2026-11-01T10:12:00.000Z'
  },
  {
    order_id: 'ORD-20261105-0002',
    user_id: 'u-agent-0001',
    product_id: 'P1002',
    amount: 899.0,
    delivery_status: 'unsigned',
    logistics_info: {
      company: '京东物流',
      tracking_no: 'JD9988776655',
      status: '运输中',
      latest: '包裹已到达【杭州转运中心】，正在派送',
      updated_at: '2026-11-06T08:30:00.000Z'
    },
    created_at: '2026-11-05T16:40:00.000Z'
  },
  {
    order_id: 'ORD-20261108-0003',
    user_id: 'u-agent-0001',
    product_id: 'P1003',
    amount: 249.0,
    delivery_status: 'unsigned',
    logistics_info: {
      company: '中通快递',
      tracking_no: 'ZT5566778899',
      status: '已揽收',
      latest: '快件已从【深圳南山仓】发出',
      updated_at: '2026-11-08T20:05:00.000Z'
    },
    created_at: '2026-11-08T09:15:00.000Z'
  },
  {
    order_id: 'ORD-20261110-0004',
    user_id: 'u-admin-0001',
    product_id: 'P1004',
    amount: 6999.0,
    delivery_status: 'unsigned',
    logistics_info: {
      company: '顺丰速运',
      tracking_no: 'SF2233445566',
      status: '运输中',
      latest: '快件已到达【上海转运中心】',
      updated_at: '2026-11-11T11:00:00.000Z'
    },
    created_at: '2026-11-10T13:20:00.000Z'
  },
  {
    order_id: 'ORD-20261112-0005',
    user_id: 'u-admin-0001',
    product_id: 'P1005',
    amount: 2999.0,
    delivery_status: 'signed',
    logistics_info: {
      company: '京东物流',
      tracking_no: 'JD1122334455',
      status: '已签收',
      latest: '快件已放至【丰巢柜】，请及时取件',
      updated_at: '2026-11-13T18:45:00.000Z'
    },
    created_at: '2026-11-12T08:00:00.000Z'
  },
  {
    order_id: 'ORD-20261115-0006',
    user_id: 'u-agent-0001',
    product_id: 'P1006',
    amount: 199.0,
    delivery_status: 'unsigned',
    logistics_info: {
      company: '圆通速递',
      tracking_no: 'YT7788990011',
      status: '派送中',
      latest: '快递员正在派送，请保持电话畅通',
      updated_at: '2026-11-16T09:10:00.000Z'
    },
    created_at: '2026-11-15T19:30:00.000Z'
  }
]

// ============ 评论 ============
export const reviews = [
  {
    review_id: 'R-0001',
    product_id: 'P1001',
    user_id: 'cust-1001',
    rating: 5,
    content: '降噪效果非常棒，地铁上几乎听不到噪音，佩戴也舒服。',
    created_at: '2026-11-04T10:00:00.000Z'
  },
  {
    review_id: 'R-0002',
    product_id: 'P1001',
    user_id: 'cust-1002',
    rating: 4,
    content: '音质不错，就是价格有点小贵，续航满意。',
    created_at: '2026-11-05T12:30:00.000Z'
  },
  {
    review_id: 'R-0003',
    product_id: 'P1001',
    user_id: 'cust-1003',
    rating: 2,
    content: '连接偶尔会断连，希望后续固件能优化。',
    created_at: '2026-11-06T09:10:00.000Z'
  },
  {
    review_id: 'R-0004',
    product_id: 'P1002',
    user_id: 'cust-1004',
    rating: 5,
    content: '鞋子很轻，跑步脚感很好，码数标准。',
    created_at: '2026-11-07T15:20:00.000Z'
  },
  {
    review_id: 'R-0005',
    product_id: 'P1003',
    user_id: 'cust-1005',
    rating: 4,
    content: '性价比高，续航确实持久，屏幕也清晰。',
    created_at: '2026-11-09T08:00:00.000Z'
  },
  {
    review_id: 'R-0006',
    product_id: 'P1006',
    user_id: 'cust-1006',
    rating: 5,
    content: '小音箱音质超出预期，户外用很方便。',
    created_at: '2026-11-10T18:40:00.000Z'
  }
]

// ============ 知识空间 ============
export const knowledgeSpaces = [
  { id: 'KS-0001', name: '退款', created_at: '2026-10-01T09:00:00.000Z' },
  { id: 'KS-0002', name: '物流', created_at: '2026-10-01T09:05:00.000Z' },
  { id: 'KS-0003', name: '商品', created_at: '2026-10-02T10:00:00.000Z' }
]

// ============ 知识库 ============
export const knowledge = [
  {
    id: 'K-0001',
    content:
      '退款政策：商品在未签收状态下可申请无理由退款；已签收商品需在签收后 7 天内联系人工客服申请，且需保证商品不影响二次销售。',
    source: '退款政策.md',
    space_id: 'KS-0001',
    metadata: { updated_by: 'admin' },
    created_at: '2026-10-01T09:00:00.000Z'
  },
  {
    id: 'K-0002',
    content:
      '物流时效：现货商品下单后 48 小时内发出；江浙沪皖一般 1-2 天送达，其他地区 3-5 天送达；偏远地区可能延迟。',
    source: '物流时效说明.md',
    space_id: 'KS-0002',
    metadata: { updated_by: 'admin' },
    created_at: '2026-10-01T09:05:00.000Z'
  },
  {
    id: 'K-0003',
    content:
      '退款到账：审核通过后，原路退回，微信/支付宝一般 1-3 个工作日到账，银行卡 3-7 个工作日到账。',
    source: '退款政策.md',
    space_id: 'KS-0001',
    metadata: { updated_by: 'admin' },
    created_at: '2026-10-01T09:06:00.000Z'
  },
  {
    id: 'K-0004',
    content:
      '商品 FAQ：蓝牙耳机支持单耳使用与双设备连接；首次配对请长按充电盒按钮 3 秒进入配对模式。',
    source: '商品FAQ.md',
    space_id: 'KS-0003',
    metadata: { updated_by: 'admin' },
    created_at: '2026-10-02T10:00:00.000Z'
  }
]

// ============ 退款审核单 ============
export const refundReviews = [
  {
    id: 'RF-20261116-0001',
    order_id: 'ORD-20261105-0002',
    user_id: 'u-agent-0001',
    amount: 899.0,
    reason: '还没收到货，临时不需要了，申请退款',
    status: 'pending',
    risk_level: 'normal',
    delivery_status_snapshot: 'unsigned',
    agent_session_id: 'sess-demo-0001',
    agent_reasoning: '用户反馈未签收，Agent 校验订单状态为 unsigned，金额 899 元低于 500 元阈值，自动创建普通审核单。',
    created_at: '2026-11-16T10:20:00.000Z',
    reviewed_at: null,
    reviewer_id: null
  },
  {
    id: 'RF-20261116-0002',
    order_id: 'ORD-20261110-0004',
    user_id: 'u-admin-0001',
    amount: 6999.0,
    reason: '手机还没到，先退了',
    status: 'pending_manual',
    risk_level: 'high',
    delivery_status_snapshot: 'unsigned',
    agent_session_id: 'sess-demo-0002',
    agent_reasoning: '用户申请退款，订单未签收，但金额 6999 元超过 500 元阈值，标记为高风险转人工审核。',
    created_at: '2026-11-16T11:05:00.000Z',
    reviewed_at: null,
    reviewer_id: null
  },
  {
    id: 'RF-20261114-0003',
    order_id: 'ORD-20261108-0003',
    user_id: 'u-agent-0001',
    amount: 249.0,
    reason: '买错了型号',
    status: 'approved',
    risk_level: 'normal',
    delivery_status_snapshot: 'unsigned',
    agent_session_id: 'sess-demo-0003',
    agent_reasoning: '订单未签收，金额低于阈值，审核通过并执行退款。',
    created_at: '2026-11-14T09:00:00.000Z',
    reviewed_at: '2026-11-14T09:40:00.000Z',
    reviewer_id: 'u-review-0001'
  },
  {
    id: 'RF-20261113-0004',
    order_id: 'ORD-20261101-0001',
    user_id: 'u-agent-0001',
    amount: 1899.0,
    reason: '收到后不想要了',
    status: 'rejected',
    risk_level: 'normal',
    delivery_status_snapshot: 'signed',
    agent_session_id: 'sess-demo-0004',
    agent_reasoning: '订单已签收，不符合未签收退款条件，审核拒绝。',
    created_at: '2026-11-13T16:20:00.000Z',
    reviewed_at: '2026-11-13T17:00:00.000Z',
    reviewer_id: 'u-review-0001'
  }
]

// ============ 会话与消息 ============
export const sessions = [
  {
    session_id: 'sess-demo-0001',
    user_id: 'u-agent-0001',
    title: '关于 Nike 跑步鞋退款',
    message_count: 4,
    last_message: '退款审核已提交，审核单号 RF-20261116-0001',
    created_at: '2026-11-16T10:15:00.000Z',
    updated_at: '2026-11-16T10:20:00.000Z',
    messages: [
      { role: 'user', content: '帮我找一下那个跑步鞋', created_at: '2026-11-16T10:15:00.000Z' },
      {
        role: 'assistant',
        content: '为你找到：\n· [P1002] Nike Air Zoom 跑步鞋 · ¥899\n需要我帮你查物流或评价吗？',
        created_at: '2026-11-16T10:15:10.000Z'
      },
      { role: 'user', content: '还没收到，帮我退款', created_at: '2026-11-16T10:19:50.000Z' },
      {
        role: 'assistant',
        content: '退款审核已提交，审核单号 RF-20261116-0001，预计2小时内处理。',
        created_at: '2026-11-16T10:20:00.000Z'
      }
    ]
  },
  {
    session_id: 'sess-demo-0002',
    user_id: 'u-admin-0001',
    title: '华为手机退款咨询',
    message_count: 2,
    last_message: '退款金额较高，已转人工审核',
    created_at: '2026-11-16T11:00:00.000Z',
    updated_at: '2026-11-16T11:05:00.000Z',
    messages: [
      { role: 'user', content: '手机还没到，先退了', created_at: '2026-11-16T11:00:00.000Z' },
      {
        role: 'assistant',
        content: '退款金额较高，已转人工审核，审核单号 RF-20261116-0002，预计24小时内处理。',
        created_at: '2026-11-16T11:05:00.000Z'
      }
    ]
  },
  {
    session_id: 'sess-demo-0003',
    user_id: 'u-agent-0001',
    title: '小米手环买错型号',
    message_count: 2,
    last_message: '退款审核已提交',
    created_at: '2026-11-14T08:55:00.000Z',
    updated_at: '2026-11-14T09:00:00.000Z',
    messages: [
      { role: 'user', content: '买错了型号，想退款', created_at: '2026-11-14T08:55:00.000Z' },
      {
        role: 'assistant',
        content: '退款审核已提交，审核单号 RF-20261114-0003，预计2小时内处理。',
        created_at: '2026-11-14T09:00:00.000Z'
      }
    ]
  }
]

// ============ 通用工具函数 ============
export function paginate(list, page = 1, pageSize = 10) {
  const total = list.length
  const start = (page - 1) * pageSize
  return {
    list: list.slice(start, start + pageSize),
    total,
    page,
    page_size: pageSize
  }
}

export function productName(productId) {
  return products.find((p) => p.product_id === productId)?.name || productId
}

export function findProductIdByText(text = '') {
  const hit = products.find((p) => text.includes(p.name.slice(0, 2)))
  return hit?.product_id || null
}

export function pickKnowledge(keywords = []) {
  const hit = knowledge.filter((k) => keywords.some((kw) => k.content.includes(kw)))
  return (hit.length ? hit : knowledge).slice(0, 2).map((k) => ({
    source: k.source,
    content: k.content
  }))
}

export function appendMessage(sessionId, userId, role, content) {
  let sess = sessions.find((s) => s.session_id === sessionId)
  if (!sess) {
    sess = {
      session_id: sessionId,
      user_id: userId,
      title: content.slice(0, 16) || '新会话',
      message_count: 0,
      last_message: '',
      created_at: nowISO(),
      updated_at: nowISO(),
      messages: []
    }
    sessions.unshift(sess)
  }
  sess.messages.push({ role, content, created_at: nowISO() })
  sess.message_count = sess.messages.length
  sess.last_message = content
  sess.updated_at = nowISO()
  return sess
}
