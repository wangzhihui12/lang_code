/**
 * Mock 接口实现。返回 Promise，模拟真实网络请求延迟。
 * 每个函数返回值结构与后端约定保持一致（见 docs/API.md）。
 */
import {
  users,
  products,
  orders,
  reviews,
  knowledge,
  knowledgeSpaces,
  refundReviews,
  sessions,
  nowISO,
  uid,
  paginate,
  productName,
  findProductIdByText,
  pickKnowledge,
  appendMessage
} from './data'

export const delay = (ms = 350) => new Promise((resolve) => setTimeout(resolve, ms))

function getCurrentUser() {
  try {
    const u = JSON.parse(localStorage.getItem('shop_user') || 'null')
    if (u) return u
  } catch {
    /* ignore */
  }
  return users[1]
}

function makeToken(user) {
  // 仅用于 mock 的假 JWT，真实 token 由后端签发
  return `mock.${btoa(unescape(encodeURIComponent(user.id)))}.${Date.now()}`
}

// ================= 认证 =================
export async function mockLogin({ username, password }) {
  await delay(500)
  const user = users.find((u) => u.username === username)
  if (!user || user.password !== password) {
    const err = new Error('用户名或密码错误')
    err.response = { status: 401, data: { detail: '用户名或密码错误' } }
    throw err
  }
  if (!user.is_active) {
    const err = new Error('账号已被禁用')
    err.response = { status: 403, data: { detail: '账号已被禁用' } }
    throw err
  }
  const { password: _pw, ...safeUser } = user
  return {
    access_token: makeToken(user),
    refresh_token: makeToken(user) + '.refresh',
    token_type: 'bearer',
    user: safeUser
  }
}

export async function mockGetProfile() {
  await delay(200)
  return getCurrentUser()
}

export async function mockRefreshToken(refreshToken) {
  await delay(300)
  const user = getCurrentUser()
  return {
    access_token: makeToken(user),
    refresh_token: refreshToken || makeToken(user) + '.refresh',
    token_type: 'bearer'
  }
}

export async function mockLogout() {
  await delay(150)
  return { success: true }
}

// ================= 商品 =================
export async function mockGetProducts({ page = 1, page_size = 10, keyword = '' } = {}) {
  await delay()
  let list = [...products]
  if (keyword) {
    const kw = keyword.toLowerCase()
    list = list.filter(
      (p) => p.name.toLowerCase().includes(kw) || p.sku.toLowerCase().includes(kw)
    )
  }
  return paginate(list, page, page_size)
}

export async function mockGetProduct(productId) {
  await delay(200)
  return products.find((p) => p.product_id === productId) || null
}

export async function mockCreateProduct(payload) {
  await delay()
  const product = {
    product_id: payload.product_id || 'P' + (1000 + products.length + 1),
    name: payload.name,
    sku: payload.sku,
    price: Number(payload.price) || 0,
    stock: Number(payload.stock) || 0,
    description: payload.description || ''
  }
  products.unshift(product)
  return product
}

export async function mockUpdateProduct(productId, payload) {
  await delay()
  const idx = products.findIndex((p) => p.product_id === productId)
  if (idx === -1) throw new Error('商品不存在')
  products[idx] = { ...products[idx], ...payload, product_id: productId }
  return products[idx]
}

export async function mockDeleteProduct(productId) {
  await delay()
  const idx = products.findIndex((p) => p.product_id === productId)
  if (idx !== -1) products.splice(idx, 1)
  return { success: true }
}

// ================= 订单 =================
export async function mockGetOrders({ page = 1, page_size = 10, delivery_status = '', keyword = '' } = {}) {
  await delay()
  let list = [...orders].sort((a, b) => (a.created_at < b.created_at ? 1 : -1))
  if (delivery_status) list = list.filter((o) => o.delivery_status === delivery_status)
  if (keyword) {
    const kw = keyword.toLowerCase()
    list = list.filter(
      (o) =>
        o.order_id.toLowerCase().includes(kw) ||
        o.product_id.toLowerCase().includes(kw) ||
        productName(o.product_id).toLowerCase().includes(kw)
    )
  }
  const paged = paginate(list, page, page_size)
  paged.list = paged.list.map((o) => ({ ...o, product_name: productName(o.product_id) }))
  return paged
}

export async function mockGetOrder(orderId) {
  await delay(200)
  const order = orders.find((o) => o.order_id === orderId)
  return order ? { ...order, product_name: productName(order.product_id) } : null
}

// ================= 评论 =================
export async function mockGetReviews({ page = 1, page_size = 10, product_id = '' } = {}) {
  await delay()
  let list = [...reviews].sort((a, b) => (a.created_at < b.created_at ? 1 : -1))
  if (product_id) list = list.filter((r) => r.product_id === product_id)
  const paged = paginate(list, page, page_size)
  paged.list = paged.list.map((r) => ({ ...r, product_name: productName(r.product_id) }))
  return paged
}

// ================= 知识空间 =================
function spaceDocCount(spaceId) {
  return knowledge.filter((k) => k.space_id === spaceId).length
}

export async function mockGetKnowledgeSpaces({ keyword = '' } = {}) {
  await delay()
  let list = [...knowledgeSpaces]
  if (keyword) list = list.filter((s) => s.name.includes(keyword))
  return {
    list: list.map((s) => ({ ...s, document_count: spaceDocCount(s.id) })),
    total: list.length
  }
}

export async function mockCreateKnowledgeSpace(payload) {
  await delay()
  const name = (payload.name || '').trim()
  if (!name) throw new Error('空间名称不能为空')
  if (knowledgeSpaces.some((s) => s.name === name)) throw new Error('空间名称已存在')
  const space = { id: 'KS-' + String(knowledgeSpaces.length + 1).padStart(4, '0'), name, created_at: nowISO() }
  knowledgeSpaces.push(space)
  return { ...space, document_count: 0 }
}

export async function mockUpdateKnowledgeSpace(id, payload) {
  await delay()
  const space = knowledgeSpaces.find((s) => s.id === id)
  if (!space) throw new Error('空间不存在')
  const name = (payload.name || '').trim()
  if (!name) throw new Error('空间名称不能为空')
  if (knowledgeSpaces.some((s) => s.name === name && s.id !== id)) throw new Error('空间名称已存在')
  space.name = name
  return { ...space, document_count: spaceDocCount(id) }
}

export async function mockDeleteKnowledgeSpace(id) {
  await delay()
  const idx = knowledgeSpaces.findIndex((s) => s.id === id)
  if (idx === -1) throw new Error('空间不存在')
  knowledgeSpaces.splice(idx, 1)
  knowledge.forEach((k) => {
    if (k.space_id === id) k.space_id = null
  })
  return { success: true }
}

// ================= 知识库 =================
export async function mockGetKnowledge({ keyword = '', space_id = '' } = {}) {
  await delay()
  let list = [...knowledge]
  if (keyword) list = list.filter((k) => k.content.includes(keyword) || k.source.includes(keyword))
  return { list, total: list.length }
}

export async function mockCreateKnowledge(payload) {
  await delay()
  const item = {
    id: 'K-' + String(knowledge.length + 1).padStart(4, '0'),
    content: payload.content,
    source: payload.source || '手动录入',
    space_id: payload.space_id || null,
    metadata: payload.metadata || {},
    created_at: nowISO()
  }
  knowledge.unshift(item)
  return item
}

export async function mockDeleteKnowledge(id) {
  await delay()
  const idx = knowledge.findIndex((k) => k.id === id)
  if (idx !== -1) knowledge.splice(idx, 1)
  return { success: true }
}

// ================= 退款审核 =================
export async function mockGetRefundReviews({ status = '', page = 1, page_size = 10 } = {}) {
  await delay()
  let list = [...refundReviews].sort((a, b) => (a.created_at < b.created_at ? 1 : -1))
  if (status) list = list.filter((r) => r.status === status)
  const paged = paginate(list, page, page_size)
  paged.list = paged.list.map((r) => ({ ...r, product_name: productNameByOrder(r.order_id) }))
  return paged
}

function productNameByOrder(orderId) {
  const order = orders.find((o) => o.order_id === orderId)
  return order ? productName(order.product_id) : ''
}

export async function mockApproveRefund(id, payload = {}) {
  await delay(500)
  const item = refundReviews.find((r) => r.id === id)
  if (!item) throw new Error('审核单不存在')
  const user = getCurrentUser()
  item.status = 'approved'
  item.reviewed_at = nowISO()
  item.reviewer_id = user.id
  item.review_remark = payload.reason || '审核通过'
  return item
}

export async function mockRejectRefund(id, payload = {}) {
  await delay(500)
  const item = refundReviews.find((r) => r.id === id)
  if (!item) throw new Error('审核单不存在')
  const user = getCurrentUser()
  item.status = 'rejected'
  item.reviewed_at = nowISO()
  item.reviewer_id = user.id
  item.review_remark = payload.reason || '审核拒绝'
  return item
}

// ================= 会话 =================
export async function mockGetSessions({ keyword = '' } = {}) {
  await delay()
  let list = [...sessions].sort((a, b) => (a.updated_at < b.updated_at ? 1 : -1))
  if (keyword) {
    list = list.filter(
      (s) => s.title.includes(keyword) || s.session_id.includes(keyword) || s.last_message.includes(keyword)
    )
  }
  return { list, total: list.length }
}

export async function mockGetSessionMessages(sessionId) {
  await delay(300)
  const sess = sessions.find((s) => s.session_id === sessionId)
  return {
    session_id: sessionId,
    user_id: sess?.user_id || '',
    messages: sess?.messages || []
  }
}

// ================= 智能客服对话 =================
const chatState = {}

export async function mockChat({ message, session_id }) {
  await delay(700)
  const sid = session_id || 'sess-' + uid().slice(-8)
  const state = chatState[sid] || (chatState[sid] = {})
  const text = (message || '').trim()
  const user = getCurrentUser()
  const userId = user.id

  let reply = ''
  let references = []
  let refund_review = null
  let intent = 'chat'

  if (/政策|规则|怎么退|退款流程|时效|FAQ|多久|到账/.test(text)) {
    intent = 'rag'
    references = pickKnowledge(['退款', '物流'])
    reply =
      '根据知识库资料为你解答：\n' +
      references.map((r) => `· ${r.content}`).join('\n') +
      '\n\n（以上内容引用自知识库，仅供参考，具体以人工客服确认为准）'
  } else if (/评价|评论|怎么样|好评|打分/.test(text)) {
    intent = 'get_reviews'
    const pid = state.lastProductId || findProductIdByText(text) || 'P1001'
    state.lastProductId = pid
    const list = reviews.filter((r) => r.product_id === pid)
    const avg = list.length
      ? (list.reduce((s, r) => s + r.rating, 0) / list.length).toFixed(1)
      : '暂无'
    reply = list.length
      ? `商品「${productName(pid)}」共 ${list.length} 条评价，平均 ${avg} 分：\n` +
        list
          .slice(0, 3)
          .map((r) => `· ${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)} ${r.content}`)
          .join('\n')
      : `商品「${productName(pid)}」暂时还没有评价。`
  } else if (/退款|退钱|退货/.test(text)) {
    intent = 'refund'
    const order =
      orders.find((o) => o.order_id === state.lastOrderId) ||
      orders.find((o) => o.user_id === userId && o.delivery_status === 'unsigned') ||
      orders.find((o) => o.user_id === userId)
    if (!order) {
      reply = '抱歉，未找到可退款的订单，请先告诉我商品名称或订单号。'
    } else if (order.delivery_status !== 'unsigned') {
      reply = `订单 ${order.order_id} 已签收，无法通过此流程退款，请联系人工客服处理。`
    } else {
      const high = order.amount > 500
      const review = {
        id: 'RF-' + uid().slice(-8).toUpperCase(),
        order_id: order.order_id,
        user_id: userId,
        amount: order.amount,
        reason: text,
        status: high ? 'pending_manual' : 'pending',
        risk_level: high ? 'high' : 'normal',
        delivery_status_snapshot: order.delivery_status,
        agent_session_id: sid,
        agent_reasoning: '用户通过智能客服发起退款，Agent 实时校验订单为未签收状态后创建审核单。',
        created_at: nowISO(),
        reviewed_at: null,
        reviewer_id: null
      }
      refundReviews.unshift(review)
      refund_review = review
      reply = high
        ? `退款金额较高（¥${order.amount}），已转人工审核，审核单号 ${review.id}，预计24小时内处理。`
        : `退款审核已提交，审核单号 ${review.id}，预计2小时内处理。`
    }
  } else if (/到哪|物流|订单|发货|签收|快递|派送/.test(text)) {
    intent = 'get_order'
    const pid = state.lastProductId || findProductIdByText(text)
    const order =
      (pid && orders.find((o) => o.user_id === userId && o.product_id === pid)) ||
      orders.find((o) => o.user_id === userId)
    if (!order) {
      reply = '未查询到相关订单，请提供商品名称或订单号。'
    } else {
      state.lastOrderId = order.order_id
      state.lastProductId = order.product_id
      reply =
        `订单 ${order.order_id}\n` +
        `商品：${productName(order.product_id)}\n` +
        `金额：¥${order.amount}\n` +
        `状态：${order.delivery_status === 'signed' ? '已签收' : '未签收'}\n` +
        `物流：${order.logistics_info.company} ${order.logistics_info.tracking_no}\n` +
        `最新：${order.logistics_info.latest}`
    }
  } else if (/找|搜索|耳机|鞋|手机|手环|音箱|吹风机|商品|买/.test(text)) {
    intent = 'search_product'
    const kw = extractKeyword(text)
    let list = kw
      ? products.filter(
          (p) => p.name.includes(kw) || p.sku.toLowerCase().includes(kw.toLowerCase())
        )
      : []
    if (!list.length) list = products.slice(0, 3)
    if (list.length) state.lastProductId = list[0].product_id
    reply =
      '为你找到以下商品：\n' +
      list.map((p) => `· [${p.product_id}] ${p.name} · ¥${p.price}`).join('\n') +
      '\n\n请告诉我具体是哪一个，我可以帮你查物流或评价～'
  } else {
    reply =
      '您好，我是商城智能客服，可以帮你：\n' +
      '1. 搜索商品（如“找蓝牙耳机”）\n' +
      '2. 查询订单物流（如“耳机到哪了”）\n' +
      '3. 查看商品评价（如“这个耳机评价怎么样”）\n' +
      '4. 发起退款（如“还没收到，帮我退款”）\n' +
      '5. 解答退款政策（如“退款政策是什么”）'
  }

  appendMessage(sid, userId, 'user', text)
  appendMessage(sid, userId, 'assistant', reply)
  return { reply, session_id: sid, intent, references, refund_review }
}

function extractKeyword(text) {
  const words = ['蓝牙耳机', '耳机', '跑步鞋', '运动鞋', '鞋', '手机', '手环', '音箱', '吹风机']
  return words.find((w) => text.includes(w)) || ''
}

// ================= 用户管理 =================
export async function mockGetUsers() {
  await delay()
  return {
    list: users.map(({ password: _pw, ...u }) => u),
    total: users.length
  }
}

export async function mockCreateUser(payload) {
  await delay()
  const user = {
    id: uid('u'),
    username: payload.username,
    password: payload.password || '123456',
    role: payload.role || 'agent',
    display_name: payload.display_name || payload.username,
    is_active: true,
    created_at: nowISO()
  }
  users.push(user)
  const { password: _pw, ...safe } = user
  return safe
}

export async function mockToggleUserActive(id, isActive) {
  await delay()
  const user = users.find((u) => u.id === id)
  if (user) user.is_active = isActive
  return { success: true }
}
