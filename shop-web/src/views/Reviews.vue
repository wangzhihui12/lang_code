<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">评论管理</h3>
        <p class="page-subtitle">智能客服会根据商品评论回答“这个商品评价怎么样”</p>
      </div>
    </div>

    <div class="toolbar">
      <el-select
        v-model="productId"
        placeholder="按商品筛选"
        clearable
        style="width: 280px"
        @change="loadData(1)"
      >
        <el-option
          v-for="p in productOptions"
          :key="p.product_id"
          :label="`${p.name}（${p.product_id}）`"
          :value="p.product_id"
        />
      </el-select>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="review_id" label="评论ID" width="110">
        <template #default="{ row }"><span class="mono">{{ row.review_id }}</span></template>
      </el-table-column>
      <el-table-column prop="product_name" label="商品" min-width="180" show-overflow-tooltip />
      <el-table-column prop="user_id" label="用户" width="130">
        <template #default="{ row }"><span class="mono">{{ row.user_id }}</span></template>
      </el-table-column>
      <el-table-column label="评分" width="160">
        <template #default="{ row }">
          <el-rate :model-value="row.rating" disabled show-score text-color="#f59e0b" />
        </template>
      </el-table-column>
      <el-table-column prop="content" label="评论内容" min-width="260" show-overflow-tooltip />
      <el-table-column label="评论时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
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
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getReviews } from '@/api/review'
import { getProducts } from '@/api/product'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const productId = ref('')
const productOptions = ref([])

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}

async function loadData(p) {
  if (typeof p === 'number') page.value = p
  loading.value = true
  try {
    const res = await getReviews({ page: page.value, page_size: pageSize, product_id: productId.value })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  productId.value = ''
  loadData(1)
}

async function loadProducts() {
  const res = await getProducts({ page: 1, page_size: 100 })
  productOptions.value = res.list
}

onMounted(() => {
  loadProducts()
  loadData()
})
</script>

<style scoped>
.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
</style>
