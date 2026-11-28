<template>
  <div class="chat-shell">
    <div class="chat-header">
      <div class="chat-title">
        <el-avatar :size="38" class="bot-avatar"><el-icon><Service /></el-icon></el-avatar>
        <div>
          <div class="bot-name">智能客服 Agent</div>
          <div class="bot-status"><span class="dot"></span> 在线 · 会话 {{ shortSession }}</div>
        </div>
      </div>
      <el-button :icon="RefreshLeft" @click="newSession">新会话</el-button>
    </div>

    <div ref="scrollRef" class="chat-body">
      <div v-for="(msg, idx) in messages" :key="idx" class="msg-row" :class="msg.role">
        <el-avatar :size="34" :class="msg.role === 'user' ? 'user-avatar' : 'bot-avatar'">
          <el-icon v-if="msg.role === 'assistant'"><Service /></el-icon>
          <span v-else>{{ userAvatarText }}</span>
        </el-avatar>
        <div class="msg-content">
          <div class="bubble" :class="msg.role">
            <div class="bubble-text">{{ msg.content }}</div>

            <div v-if="msg.candidates && msg.candidates.length" class="candidates">
              <div class="candidates-title">
                <el-icon><Goods /></el-icon> 为你找到以下商品，请选择一个
              </div>
              <el-radio-group
                v-model="msg.selectedProductId"
                :disabled="msg.selectionConfirmed"
                class="candidates-list"
              >
                <el-radio
                  v-for="c in msg.candidates"
                  :key="c.product_id"
                  :value="c.product_id"
                  border
                  class="candidate-item"
                >
                  <span class="cand-name">{{ c.name }}</span>
                  <span class="cand-price">¥{{ c.price }}</span>
                  <span v-if="c.stock != null" class="cand-stock">库存 {{ c.stock }}</span>
                </el-radio>
              </el-radio-group>
              <div class="candidates-actions">
                <el-button
                  type="primary"
                  size="small"
                  :disabled="!msg.selectedProductId || msg.selectionConfirmed || sending"
                  @click="confirmCandidate(msg)"
                >
                  {{ msg.selectionConfirmed ? '已选择' : '确认选择' }}
                </el-button>
              </div>
            </div>

            <div v-if="msg.references && msg.references.length" class="refs">
              <div class="refs-title"><el-icon><Reading /></el-icon> 参考资料</div>
              <div class="refs-list">
                <el-tooltip
                  v-for="(r, i) in msg.references"
                  :key="i"
                  :content="r.content"
                  placement="top"
                  :show-after="200"
                >
                  <el-tag size="small" effect="plain" type="info">{{ r.source }}</el-tag>
                </el-tooltip>
              </div>
            </div>

            <div v-if="msg.refund_review" class="refund-card">
              <div class="refund-head">
                <span>退款审核单</span>
                <el-tag
                  :type="msg.refund_review.risk_level === 'high' ? 'danger' : 'success'"
                  size="small"
                  effect="dark"
                >
                  {{ msg.refund_review.risk_level === 'high' ? '高风险' : '普通' }}
                </el-tag>
              </div>
              <div class="refund-row"><span>审核单号</span><span class="mono">{{ msg.refund_review.id }}</span></div>
              <div class="refund-row"><span>订单号</span><span class="mono">{{ msg.refund_review.order_id }}</span></div>
              <div class="refund-row"><span>退款金额</span><span class="amount">¥{{ msg.refund_review.amount }}</span></div>
              <div class="refund-row">
                <span>状态</span>
                <span>{{ refundStatusText(msg.refund_review.status) }}</span>
              </div>
            </div>
          </div>
          <div class="msg-time">{{ msg.time }}</div>
        </div>
      </div>

      <div v-if="sending" class="msg-row assistant">
        <el-avatar :size="34" class="bot-avatar"><el-icon><Service /></el-icon></el-avatar>
        <div class="bubble assistant typing">
          <span></span><span></span><span></span>
        </div>
      </div>
    </div>

    <div class="chat-input">
      <div class="suggestions">
        <el-tag
          v-for="s in suggestions"
          :key="s"
          effect="plain"
          round
          class="suggestion"
          @click="useSuggestion(s)"
        >
          {{ s }}
        </el-tag>
      </div>
      <div class="input-row">
        <el-input
          v-model="input"
          type="textarea"
          :rows="2"
          resize="none"
          placeholder="输入你的问题，例如：耳机到哪了？帮我退款"
          @keydown.enter.exact.prevent="onSend"
        />
        <el-button
          type="primary"
          :icon="Promotion"
          :loading="sending"
          class="send-btn"
          :disabled="!input.trim()"
          @click="onSend"
        >
          发送
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { RefreshLeft, Promotion, Service, Reading, Goods } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { sendMessage } from '@/api/chat'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const messages = ref([])
const input = ref('')
const sending = ref(false)
const sessionId = ref('')
const scrollRef = ref()

const suggestions = [
  '帮我找一下蓝牙耳机',
  '耳机到哪了',
  '这个耳机评价怎么样',
  '还没收到，帮我退款',
  '退款政策是什么'
]

const shortSession = computed(() => (sessionId.value ? sessionId.value.slice(-8) : '—'))
const userAvatarText = computed(() => (auth.user?.display_name || 'U').slice(-2))

function nowText() {
  return new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

function genSessionId() {
  return 'sess-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6)
}

function refundStatusText(s) {
  const map = {
    pending: '待审核',
    pending_manual: '待人工审核',
    approved: '已通过',
    rejected: '已拒绝'
  }
  return map[s] || s
}

function scrollToBottom() {
  nextTick(() => {
    const el = scrollRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function pushWelcome() {
  messages.value.push({
    role: 'assistant',
    content:
      '您好，我是商城智能客服 👋\n可以帮你搜索商品、查询订单物流、查看商品评价、发起退款或解答退款政策。请问有什么可以帮你？',
    time: nowText()
  })
}

function newSession() {
  sessionId.value = genSessionId()
  messages.value = []
  pushWelcome()
  scrollToBottom()
}

function useSuggestion(text) {
  input.value = text
  onSend()
}

async function sendToBackend(text, extra = {}) {
  const user_id = auth.userId || auth.user?.id || ''
  const res = await sendMessage({ messages: text, user_id, session_id: sessionId.value, ...extra })
  if (res && res.session_id) sessionId.value = res.session_id
  messages.value.push({
    role: 'assistant',
    content: res?.reply ?? res?.content ?? '（未获取到回复）',
    references: res?.references || [],
    refund_review: res?.refund_review || null,
    candidates: res?.candidates || [],
    need_select: !!res?.need_select,
    selectedProductId: '',
    selectionConfirmed: false,
    time: nowText()
  })
}

async function onSend() {
  const text = input.value.trim()
  if (!text || sending.value) return
  messages.value.push({ role: 'user', content: text, time: nowText() })
  input.value = ''
  sending.value = true
  scrollToBottom()

  try {
    await sendToBackend(text)
  } catch (e) {
    ElMessage.error('客服回复失败，请稍后重试')
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

async function confirmCandidate(msg) {
  if (!msg.selectedProductId || msg.selectionConfirmed || sending.value) return
  const chosen = (msg.candidates || []).find((c) => c.product_id === msg.selectedProductId)
  if (!chosen) return

  msg.selectionConfirmed = true
  const text = `我选择：${chosen.name}`
  messages.value.push({ role: 'user', content: text, time: nowText() })
  sending.value = true
  scrollToBottom()

  try {
    await sendToBackend(text, { selected_product_id: chosen.product_id })
  } catch (e) {
    msg.selectionConfirmed = false
    ElMessage.error('选择失败，请稍后重试')
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

onMounted(() => {
  newSession()
})
</script>

<style scoped>
.chat-shell {
  height: calc(100vh - 108px);
  background: #fff;
  border-radius: var(--card-radius);
  box-shadow: 0 6px 24px rgba(31, 36, 48, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 20px;
  border-bottom: 1px solid #eef0f6;
}
.chat-title {
  display: flex;
  align-items: center;
  gap: 12px;
}
.bot-avatar {
  background: var(--brand-gradient);
  color: #fff;
}
.user-avatar {
  background: #0ea5e9;
  color: #fff;
  font-size: 12px;
}
.bot-name {
  font-weight: 700;
  font-size: 15px;
}
.bot-status {
  font-size: 12px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 5px;
}
.bot-status .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 6px #22c55e;
}

.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 22px 24px;
  background: #fafbff;
}
.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}
.msg-row.user {
  flex-direction: row-reverse;
}
.msg-content {
  max-width: 72%;
  display: flex;
  flex-direction: column;
}
.msg-row.user .msg-content {
  align-items: flex-end;
}
.bubble {
  padding: 12px 16px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.7;
}
.bubble.assistant {
  background: #fff;
  border: 1px solid #eef0f6;
  border-top-left-radius: 4px;
  box-shadow: 0 2px 8px rgba(31, 36, 48, 0.04);
}
.bubble.user {
  background: var(--brand-gradient);
  color: #fff;
  border-top-right-radius: 4px;
}
.bubble-text {
  white-space: pre-wrap;
  word-break: break-word;
}
.msg-time {
  font-size: 11px;
  color: #b0b4c4;
  margin-top: 6px;
}

.refs {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed #e6e8f0;
}
.refs-title {
  font-size: 12px;
  color: #8b90a0;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 8px;
}
.refs-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.refund-card {
  margin-top: 12px;
  border: 1px solid #fde3c4;
  background: #fffaf3;
  border-radius: 10px;
  padding: 12px 14px;
}
.refund-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
  font-size: 13px;
  margin-bottom: 8px;
}
.refund-row {
  display: flex;
  justify-content: space-between;
  font-size: 12.5px;
  color: #6b7280;
  padding: 3px 0;
}
.amount {
  color: #ef4444;
  font-weight: 700;
}

.typing {
  display: flex;
  gap: 5px;
  align-items: center;
  padding: 16px;
}
.typing span {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #b8bce0;
  animation: bounce 1.2s infinite ease-in-out;
}
.typing span:nth-child(2) {
  animation-delay: 0.15s;
}
.typing span:nth-child(3) {
  animation-delay: 0.3s;
}
@keyframes bounce {
  0%, 80%, 100% {
    transform: scale(0.6);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

.chat-input {
  border-top: 1px solid #eef0f6;
  padding: 14px 20px 18px;
}
.suggestions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 10px;
}
.suggestion {
  cursor: pointer;
  transition: all 0.15s;
}
.suggestion:hover {
  color: var(--brand-primary);
  border-color: var(--brand-primary);
}
.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}
.send-btn {
  height: 54px;
  width: 96px;
  border: none;
  background: var(--brand-gradient);
}

.candidates {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #e6e8f0;
}
.candidates-title {
  font-size: 12px;
  color: #8b90a0;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 10px;
}
.candidates-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}
.candidate-item {
  width: 100%;
  height: auto;
  margin: 0;
  padding: 8px 12px;
}
.candidate-item :deep(.el-radio__label) {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.cand-name {
  font-weight: 600;
  color: #1f2430;
}
.cand-price {
  color: #ef4444;
  font-weight: 700;
}
.cand-stock {
  color: #8b90a0;
  font-size: 12px;
}
.candidates-actions {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}
</style>
