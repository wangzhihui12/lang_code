<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">订单管理</h3>
        <p class="page-subtitle">订单的签收状态是智能客服退款校验的核心字段</p>
      </div>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="按订单号 / 商品搜索"
        :prefix-icon="Search"
        clearable
        style="width: 260px"
        @keyup.enter="loadData(1)"
        @clear="loadData(1)"
      />
      <el-select v-model="status" placeholder="签收状态" clearable style="width: 160px" @change="loadData(1)">
        <el-option label="未签收" value="unsigned" />
        <el-option label="已签收" value="signed" />
      </el-select>
      <el-button type="primary" plain @click="loadData(1)">搜索</el-button>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="order_id" label="订单号" width="180">
        <template #default="{ row }"><span class="mono">{{ row.order_id }}</span></template>
      </el-table-column>
      <el-table-column prop="product_name" label="商品" min-width="180" show-overflow-tooltip />
      <el-table-column prop="amount" label="金额" width="120">
        <template #default="{ row }"><span class="price">¥{{ row.amount }}</span></template>
      </el-table-column>
      <el-table-column label="签收状态" width="120">
        <template #default="{ row }">
          <el-tag :type="row.delivery_status === 'signed' ? 'success' : 'warning'" effect="light">
            {{ row.delivery_status === 'signed' ? '已签收' : '未签收' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="物流公司" width="130">
        <template #default="{ row }">{{ row.logistics_info?.company }}</template>
      </el-table-column>
      <el-table-column label="下单时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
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

    <el-drawer v-model="drawerVisible" title="订单详情" size="460px">
      <template v-if="current">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="订单号">
            <span class="mono">{{ current.order_id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="商品">{{ current.product_name }}</el-descriptions-item>
          <el-descriptions-item label="金额">
            <span class="price">¥{{ current.amount }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="签收状态">
            <el-tag :type="current.delivery_status === 'signed' ? 'success' : 'warning'" effect="light">
              {{ current.delivery_status === 'signed' ? '已签收' : '未签收' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="下单时间">{{ formatTime(current.created_at) }}</el-descriptions-item>
        </el-descriptions>

        <h4 class="section-title">物流信息</h4>
        <el-descriptions :column="1" border>
          <el-descriptions-item label="物流公司">{{ current.logistics_info?.company }}</el-descriptions-item>
          <el-descriptions-item label="运单号">
            <span class="mono">{{ current.logistics_info?.tracking_no }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="当前状态">{{ current.logistics_info?.status }}</el-descriptions-item>
        </el-descriptions>

        <h4 class="section-title">物流轨迹</h4>
        <el-timeline>
          <el-timeline-item
            :timestamp="formatTime(current.logistics_info?.updated_at)"
            placement="top"
            type="primary"
          >
            {{ current.logistics_info?.latest }}
          </el-timeline-item>
        </el-timeline>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { getOrders } from '@/api/order'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const keyword = ref('')
const status = ref('')

const drawerVisible = ref(false)
const current = ref(null)

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}

async function loadData(p) {
  if (typeof p === 'number') page.value = p
  loading.value = true
  try {
    const res = await getOrders({
      page: page.value,
      page_size: pageSize,
      keyword: keyword.value,
      delivery_status: status.value
    })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  status.value = ''
  loadData(1)
}

function openDetail(row) {
  current.value = row
  drawerVisible.value = true
}

onMounted(loadData)
</script>

<style scoped>
.price {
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
  color: #333;
}
</style>
