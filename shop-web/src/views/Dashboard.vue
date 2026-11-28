<template>
  <div>
    <div class="welcome">
      <div>
        <h2 class="welcome-title">你好，{{ auth.user?.display_name || auth.user?.username }} 👋</h2>
        <p class="welcome-sub">{{ today }} · 欢迎回到商城后台智能客服系统</p>
      </div>
      <el-button type="primary" :icon="Refresh" @click="loadData" :loading="loading">刷新数据</el-button>
    </div>

    <el-row :gutter="16" class="stat-row">
      <el-col :xs="12" :sm="12" :md="6" v-for="card in statCards" :key="card.key">
        <div class="stat-card" :style="{ '--accent': card.color }">
          <div class="stat-icon">
            <el-icon><component :is="card.icon" /></el-icon>
          </div>
          <div class="stat-body">
            <div class="stat-value">{{ card.value }}</div>
            <div class="stat-label">{{ card.label }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :xs="24" :md="15">
        <div class="page-card">
          <div class="page-header">
            <div>
              <h3 class="page-title">待处理退款审核</h3>
              <p class="page-subtitle">来自智能客服 Agent 自动创建的退款审核单</p>
            </div>
            <el-button text type="primary" @click="$router.push('/refunds')">进入工作台 →</el-button>
          </div>
          <el-table :data="pendingRefunds" v-loading="loading" size="large">
            <el-table-column prop="id" label="审核单号" min-width="170">
              <template #default="{ row }"><span class="mono">{{ row.id }}</span></template>
            </el-table-column>
            <el-table-column prop="product_name" label="商品" min-width="150" />
            <el-table-column prop="amount" label="金额" width="110">
              <template #default="{ row }">
                <span class="amount">¥{{ row.amount }}</span>
              </template>
            </el-table-column>
            <el-table-column label="风险" width="90">
              <template #default="{ row }">
                <el-tag :type="row.risk_level === 'high' ? 'danger' : 'info'" size="small" effect="light">
                  {{ row.risk_level === 'high' ? '高' : '普通' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="row.status === 'pending_manual' ? 'warning' : 'primary'" size="small" effect="light">
                  {{ row.status === 'pending_manual' ? '待人工' : '待审核' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!loading && pendingRefunds.length === 0" description="暂无待处理审核单" />
        </div>
      </el-col>

      <el-col :xs="24" :md="9">
        <div class="page-card">
          <div class="page-header">
            <h3 class="page-title">订单签收状态</h3>
          </div>
          <div class="dist-item" v-for="d in deliveryDist" :key="d.label">
            <div class="dist-head">
              <span>{{ d.label }}</span>
              <span class="muted">{{ d.count }} 单</span>
            </div>
            <el-progress
              :percentage="d.percent"
              :color="d.color"
              :stroke-width="10"
              :show-text="false"
            />
          </div>

          <el-divider />

          <div class="page-header" style="margin-bottom: 12px">
            <h3 class="page-title" style="font-size: 15px">快捷入口</h3>
          </div>
          <div class="quick-grid">
            <div class="quick-item" v-for="q in quickActions" :key="q.path" @click="$router.push(q.path)">
              <el-icon :style="{ color: q.color }"><component :is="q.icon" /></el-icon>
              <span>{{ q.label }}</span>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { getProducts } from '@/api/product'
import { getOrders } from '@/api/order'
import { getRefundReviews } from '@/api/refund'
import { getSessions } from '@/api/session'

const auth = useAuthStore()
const loading = ref(false)

const productTotal = ref(0)
const orderTotal = ref(0)
const pendingRefunds = ref([])
const sessionTotal = ref(0)
const allRefunds = ref([])
const orders = ref([])

const today = new Date().toLocaleDateString('zh-CN', {
  year: 'numeric',
  month: 'long',
  day: 'numeric',
  weekday: 'long'
})

const statCards = computed(() => [
  { key: 'products', label: '商品总数', value: productTotal.value, icon: 'Goods', color: '#4f46e5' },
  { key: 'orders', label: '订单总数', value: orderTotal.value, icon: 'List', color: '#0ea5e9' },
  {
    key: 'refunds',
    label: '待审核退款',
    value: allRefunds.value.filter((r) => r.status === 'pending' || r.status === 'pending_manual').length,
    icon: 'Tickets',
    color: '#f59e0b'
  },
  { key: 'sessions', label: '客服会话', value: sessionTotal.value, icon: 'ChatDotRound', color: '#22c55e' }
])

const deliveryDist = computed(() => {
  const signed = orders.value.filter((o) => o.delivery_status === 'signed').length
  const unsigned = orders.value.filter((o) => o.delivery_status === 'unsigned').length
  const total = orders.value.length || 1
  return [
    { label: '已签收', count: signed, percent: Math.round((signed / total) * 100), color: '#22c55e' },
    { label: '未签收', count: unsigned, percent: Math.round((unsigned / total) * 100), color: '#f59e0b' }
  ]
})

const quickActions = computed(() => {
  const role = auth.role
  const all = [
    { label: '智能客服', path: '/chat', icon: 'ChatDotRound', color: '#4f46e5', roles: ['admin', 'agent'] },
    { label: '退款审核', path: '/refunds', icon: 'Tickets', color: '#f59e0b', roles: ['admin', 'reviewer'] },
    { label: '商品管理', path: '/products', icon: 'Goods', color: '#0ea5e9', roles: ['admin', 'agent'] },
    { label: '订单管理', path: '/orders', icon: 'List', color: '#8b5cf6', roles: ['admin', 'agent'] },
    { label: '知识库', path: '/knowledge', icon: 'Reading', color: '#10b981', roles: ['admin'] },
    { label: '会话记录', path: '/sessions', icon: 'ChatLineSquare', color: '#ec4899', roles: ['admin', 'reviewer'] }
  ]
  return all.filter((a) => a.roles.includes(role))
})

async function loadData() {
  loading.value = true
  try {
    const [pRes, oRes, rRes, sRes, rAll] = await Promise.all([
      getProducts({ page: 1, page_size: 1 }),
      getOrders({ page: 1, page_size: 100 }),
      getRefundReviews({ page: 1, page_size: 5 }),
      getSessions(),
      getRefundReviews({ page: 1, page_size: 100 })
    ])
    productTotal.value = pRes.total
    orders.value = oRes.list
    orderTotal.value = oRes.total
    pendingRefunds.value = rRes.list.filter((r) => r.status === 'pending' || r.status === 'pending_manual')
    sessionTotal.value = sRes.total
    allRefunds.value = rAll.list
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.welcome {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}
.welcome-title {
  font-size: 22px;
  margin: 0;
}
.welcome-sub {
  color: var(--text-muted);
  font-size: 13px;
  margin: 6px 0 0;
}

.stat-row {
  margin-bottom: 16px;
}
.stat-card {
  background: #fff;
  border-radius: var(--card-radius);
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 6px 24px rgba(31, 36, 48, 0.06);
  border-left: 4px solid var(--accent);
  transition: transform 0.18s, box-shadow 0.18s;
}
.stat-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 12px 28px rgba(31, 36, 48, 0.1);
}
.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: var(--accent);
  background: color-mix(in srgb, var(--accent) 14%, white);
}
.stat-value {
  font-size: 26px;
  font-weight: 800;
  line-height: 1;
}
.stat-label {
  color: var(--text-muted);
  font-size: 13px;
  margin-top: 6px;
}

.amount {
  color: #ef4444;
  font-weight: 700;
}

.dist-item {
  margin-bottom: 18px;
}
.dist-head {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  margin-bottom: 8px;
}

.quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.quick-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  border-radius: 10px;
  background: #f7f8fc;
  cursor: pointer;
  font-size: 13px;
  transition: all 0.15s;
}
.quick-item:hover {
  background: #eef0fb;
  transform: translateY(-1px);
}
.quick-item .el-icon {
  font-size: 17px;
}
</style>
