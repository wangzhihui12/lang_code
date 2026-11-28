<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">知识空间管理</h3>
        <p class="page-subtitle">每个知识库文档所属的集合/分类；删除空间后，下属文档会自动归为未分类</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新建空间</el-button>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索空间名称"
        :prefix-icon="Search"
        clearable
        style="width: 300px"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-button type="primary" plain @click="loadData">搜索</el-button>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column type="selection" width="55" />
      <el-table-column prop="id" label="编号" width="150">
        <template #default="{ row }"><span class="mono">{{ row.id }}</span></template>
      </el-table-column>
      <el-table-column prop="name" label="名称" min-width="240" show-overflow-tooltip />
      <el-table-column prop="document_count" label="下属文档数" width="140">
        <template #default="{ row }">{{ row.document_count }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="220">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑空间' : '新建空间'" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入知识空间名称，如 退款 / 物流 / 商品" />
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
import {
  getKnowledgeSpaces,
  createKnowledgeSpace,
  updateKnowledgeSpace,
  deleteKnowledgeSpace
} from '@/api/knowledge-space'

const loading = ref(false)
const list = ref([])
const keyword = ref('')

const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref(false)
const editingId = ref('')
const formRef = ref()
const form = reactive({ name: '' })

const rules = {
  name: [{ required: true, message: '请输入空间名称', trigger: 'blur' }]
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleDateString('zh-CN')
}

async function loadData() {
  loading.value = true
  try {
    const res = await getKnowledgeSpaces({ keyword: keyword.value })
    list.value = res.list || res
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  loadData()
}

function openCreate() {
  editing.value = false
  editingId.value = ''
  Object.assign(form, { name: '' })
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = true
  editingId.value = row.id
  Object.assign(form, { name: row.name })
  dialogVisible.value = true
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (editing.value) {
        await updateKnowledgeSpace(editingId.value, { name: form.name })
        ElMessage.success('空间已更新')
      } else {
        await createKnowledgeSpace({ name: form.name })
        ElMessage.success('空间已创建')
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
    await ElMessageBox.confirm(`确定删除空间「${row.name}」吗？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await deleteKnowledgeSpace(row.id)
    ElMessage.success('已删除，其下文档将归为未分类')
    loadData()
  } catch {
    /* 取消 */
  }
}

onMounted(loadData)
</script>

<style scoped>
.mono {
  font-variant-numeric: tabular-nums;
  color: #a3a8ba;
}
</style>
