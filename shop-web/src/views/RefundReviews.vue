<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">退款审核工作台</h3>
        <p class="page-subtitle">审核 Agent 自动创建的退款单；通过后将调用退款服务执行实际退款</p>
      </div>
      <el-button :icon="Refresh" @click="loadData">刷新</el-button>
    </div>

    <el-tabs v-model="activeStatus" @tab-change="loadData">
      <el-tab-pane label="全部" name="all" />
      <el-tab-pane label="待审核" name="pending" />
      <el-tab-pane label="待人工（高风险）" name="pending_manual" />
      <el-tab-pane label="已通过" name="approved" />
      <el-tab-pane label="已拒绝" name="rejected" />
    </el-tabs>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="id" label="审核单号" min-width="170">
        <template #default="{ row }"><span class="mono">{{ row.id }}</span></template>
      </el-table-column>
      <el-table-column prop="order_id" label="订单号" min-width="170">
        <template #default="{ row }"><span class="mono">{{ row.order_id }}</span></template>
      </el-table-column>
      <el-table-column prop="product_name" label="商品" min-width="150" show-overflow-tooltip />
      <el-table-column prop="amount" label="金额" width="110">
        <template #default="{ row }"><span class="amount">¥{{ row.amount }}</span></template>
      </el-table-column>
      <el-table-column label="风险" width="90">
        <template #default="{ row }">
          <el-tag :type="row.risk_level === 'high' ? 'danger' : 'info'" size="small" effect="light">
            {{ row.risk_level === 'high' ? '高' : '普通' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="签收快照" width="110">
        <template #default="{ row }">
          <el-tag :type="row.delivery_status_snapshot === 'signed' ? 'success' : 'warning'" size="small" effect="plain">
            {{ row.delivery_status_snapshot === 'signed' ? '已签收' : '未签收' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)" size="small" effect="light">
            {{ statusText(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="210" fixed="right">
        <template #default="{ row }">
          <template v-if="row.status === 'pending' || row.status === 'pending_manual'">
            <el-button text type="success" size="small" @click="onApprove(row)">通过</el-button>
            <el-button text type="danger" size="small" @click="onReject(row)">拒绝</el-button>
          </template>
          <el-button text type="primary" size="small" @click="openDetail(row)">详情</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        background
        @current-change="loadData"
      />
    </div>

    <!-- 详情抽屉 -->
    <el-drawer v-model="drawerVisible" title="退款审核详情" size="520px">
      <template v-if="current">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="审核单号">
            <span class="mono">{{ current.id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="订单号">
            <span class="mono">{{ current.order_id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="商品">{{ current.product_name }}</el-descriptions-item>
          <el-descriptions-item label="退款金额">
            <span class="amount">¥{{ current.amount }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="用户ID">
            <span class="mono">{{ current.user_id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="风险等级">
            <el-tag :type="current.risk_level === 'high' ? 'danger' : 'info'" size="small" effect="light">
              {{ current.risk_level === 'high' ? '高风险' : '普通' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="签收快照">
            {{ current.delivery_status_snapshot === 'signed' ? '已签收' : '未签收' }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">{{ statusText(current.status) }}</el-descriptions-item>
          <el-descriptions-item label="用户理由">{{ current.reason }}</el-descriptions-item>
          <el-descriptions-item label="会话ID">
            <span class="mono">{{ current.agent_session_id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatTime(current.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="审核时间">{{ formatTime(current.reviewed_at) }}</el-descriptions-item>
          <el-descriptions-item label="审核人">
            <span class="mono">{{ current.reviewer_id || '-' }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <h4 class="section-title">Agent 审核依据</h4>
        <div class="reason-box">{{ current.agent_reasoning }}</div>

        <h4 class="section-title">关联会话记录</h4>
        <div v-loading="msgLoading" class="session-box">
          <div v-for="(m, i) in sessionMessages" :key="i" class="session-msg" :class="m.role">
            <span class="session-role">{{ m.role === 'user' ? '用户' : 'Agent' }}</span>
            <span class="session-text">{{ m.content }}</span>
          </div>
          <el-empty v-if="!msgLoading && sessionMessages.length === 0" description="暂无会话记录" :image-size="60" />
        </div>

        <div v-if="current.status === 'pending' || current.status === 'pending_manual'" class="drawer-actions">
          <el-button type="success" @click="onApprove(current)">通过审核</el-button>
          <el-button type="danger" @click="onReject(current)">拒绝审核</el-button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'
import { getRefundReviews, approveRefund, rejectRefund } from '@/api/refund'
import { getSessionMessages } from '@/api/session'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const activeStatus = ref('all')

const drawerVisible = ref(false)
const current = ref(null)
const sessionMessages = ref([])
const msgLoading = ref(false)

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}
function statusText(s) {
  const map = { pending: '待审核', pending_manual: '待人工', approved: '已通过', rejected: '已拒绝' }
  return map[s] || s
}
function statusTag(s) {
  const map = { pending: 'primary', pending_manual: 'warning', approved: 'success', rejected: 'danger' }
  return map[s] || 'info'
}

async function loadData(p) {
  if (typeof p === 'number') page.value = p
  loading.value = true
  try {
    const res = await getRefundReviews({
      status: activeStatus.value === 'all' ? '' : activeStatus.value,
      page: page.value,
      page_size: pageSize
    })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

async function onApprove(row) {
  try {
    const { value } = await ElMessageBox.prompt('可选填写审核备注', '确认通过该退款申请？', {
      confirmButtonText: '确认通过',
      cancelButtonText: '取消',
      inputPlaceholder: '审核备注（可留空）'
    })
    await approveRefund(row.id, { reason: value })
    ElMessage.success('已通过，退款已提交执行')
    drawerVisible.value = false
    loadData()
  } catch (e) {
    /* 取消 */
  }
}

async function onReject(row) {
  try {
    const { value } = await ElMessageBox.prompt('请填写拒绝原因', '确认拒绝该退款申请？', {
      confirmButtonText: '确认拒绝',
      cancelButtonText: '取消',
      inputPattern: /\S+/,
      inputErrorMessage: '拒绝原因不能为空',
      inputPlaceholder: '请输入拒绝原因'
    })
    await rejectRefund(row.id, { reason: value })
    ElMessage.success('已拒绝该退款申请')
    drawerVisible.value = false
    loadData()
  } catch (e) {
    /* 取消 */
  }
}

async function openDetail(row) {
  current.value = row
  drawerVisible.value = true
  sessionMessages.value = []
  if (row.agent_session_id) {
    msgLoading.value = true
    try {
      const res = await getSessionMessages(row.agent_session_id)
      sessionMessages.value = res.messages
    } finally {
      msgLoading.value = false
    }
  }
}

onMounted(loadData)
</script>

<style scoped>
.amount {
  color: #ef4444;
  font-weight: 700;
}
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
.section-title {
  margin: 22px 0 12px;
  font-size: 14px;
}
.reason-box {
  background: #f7f8fc;
  border-left: 3px solid var(--brand-primary);
  padding: 12px 14px;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.7;
  color: #444a5c;
}
.session-box {
  border: 1px solid #eef0f6;
  border-radius: 10px;
  padding: 12px;
  max-height: 260px;
  overflow-y: auto;
}
.session-msg {
  display: flex;
  gap: 8px;
  font-size: 13px;
  padding: 7px 0;
  border-bottom: 1px dashed #f0f1f6;
}
.session-msg:last-child {
  border-bottom: none;
}
.session-role {
  flex-shrink: 0;
  font-weight: 700;
  color: var(--brand-primary);
  width: 44px;
}
.session-msg.assistant .session-role {
  color: #0ea5e9;
}
.session-text {
  white-space: pre-wrap;
  color: #444a5c;
  line-height: 1.6;
}
.drawer-actions {
  margin-top: 24px;
  display: flex;
  gap: 12px;
}
</style>
