<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">商品管理</h3>
        <p class="page-subtitle">维护商品基础数据，供智能客服搜索与订单关联</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新增商品</el-button>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="按名称 / SKU 搜索"
        :prefix-icon="Search"
        clearable
        style="width: 260px"
        @keyup.enter="loadData(1)"
        @clear="loadData(1)"
      />
      <el-button type="primary" plain @click="loadData(1)">搜索</el-button>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="product_id" label="商品ID" width="110">
        <template #default="{ row }"><span class="mono">{{ row.product_id }}</span></template>
      </el-table-column>
      <el-table-column prop="name" label="商品名称" min-width="200" show-overflow-tooltip />
      <el-table-column prop="sku" label="SKU" width="150">
        <template #default="{ row }"><span class="mono">{{ row.sku }}</span></template>
      </el-table-column>
      <el-table-column prop="price" label="价格" width="120">
        <template #default="{ row }"><span class="price">¥{{ row.price }}</span></template>
      </el-table-column>
      <el-table-column prop="stock" label="库存" width="100">
        <template #default="{ row }">
          <el-tag :type="row.stock > 20 ? 'success' : 'warning'" size="small" effect="light">
            {{ row.stock }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="onDelete(row)">删除</el-button>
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

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑商品' : '新增商品'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="商品ID" prop="product_id" v-if="!editing">
          <el-input v-model="form.product_id" placeholder="留空则自动生成，如 P1007" />
        </el-form-item>
        <el-form-item label="商品名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入商品名称" />
        </el-form-item>
        <el-form-item label="SKU" prop="sku">
          <el-input v-model="form.sku" placeholder="如 SKU-EP-001" />
        </el-form-item>
        <el-form-item label="价格" prop="price">
          <el-input-number v-model="form.price" :min="0" :precision="2" :step="10" style="width: 100%" />
        </el-form-item>
        <el-form-item label="库存" prop="stock">
          <el-input-number v-model="form.stock" :min="0" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="商品详情描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="onSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import { getProducts, createProduct, updateProduct, deleteProduct } from '@/api/product'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const keyword = ref('')

const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref(false)
const editingId = ref('')
const formRef = ref()
const form = reactive({
  product_id: '',
  name: '',
  sku: '',
  price: 0,
  stock: 0,
  description: ''
})

const rules = {
  name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
  sku: [{ required: true, message: '请输入 SKU', trigger: 'blur' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }]
}

async function loadData(p) {
  if (typeof p === 'number') page.value = p
  loading.value = true
  try {
    const res = await getProducts({ page: page.value, page_size: pageSize, keyword: keyword.value })
    list.value = res.list
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  loadData(1)
}

function openCreate() {
  editing.value = false
  editingId.value = ''
  Object.assign(form, { product_id: '', name: '', sku: '', price: 0, stock: 0, description: '' })
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = true
  editingId.value = row.product_id
  Object.assign(form, row)
  dialogVisible.value = true
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (editing.value) {
        await updateProduct(editingId.value, { ...form })
        ElMessage.success('商品已更新')
      } else {
        await createProduct({ ...form })
        ElMessage.success('商品已创建')
      }
      dialogVisible.value = false
      loadData()
    } finally {
      saving.value = false
    }
  })
}

async function onDelete(row) {
  try {
    await ElMessageBox.confirm(`确定删除商品「${row.name}」吗？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await deleteProduct(row.product_id)
    ElMessage.success('已删除')
    loadData()
  } catch {
    /* 取消 */
  }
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
</style>
