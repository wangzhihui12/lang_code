<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">用户与权限</h3>
        <p class="page-subtitle">管理客服、审核员、管理员账号及角色权限</p>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新增用户</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column label="用户" min-width="180">
        <template #default="{ row }">
          <div class="user-cell">
            <el-avatar :size="34" class="avatar">{{ (row.display_name || row.username).slice(-2) }}</el-avatar>
            <div>
              <div class="uname">{{ row.display_name || row.username }}</div>
              <div class="mono uid">{{ row.username }}</div>
            </div>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="id" label="用户ID" min-width="170">
        <template #default="{ row }"><span class="mono">{{ row.id }}</span></template>
      </el-table-column>
      <el-table-column label="角色" width="130">
        <template #default="{ row }">
          <el-tag :type="roleTag(row.role)" effect="light">{{ roleText(row.role) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-switch
            :model-value="row.is_active"
            @change="(val) => onToggle(row, val)"
            inline-prompt
            active-text="启用"
            inactive-text="禁用"
          />
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="180">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="新增用户" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="登录名" prop="username">
          <el-input v-model="form.username" placeholder="用于登录的用户名" />
        </el-form-item>
        <el-form-item label="显示名" prop="display_name">
          <el-input v-model="form.display_name" placeholder="如 客服·小明" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="初始密码" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="客服（agent）" value="agent" />
            <el-option label="审核员（reviewer）" value="reviewer" />
            <el-option label="管理员（admin）" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="onSubmit">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getUsers, createUser, toggleUserActive } from '@/api/user'

const loading = ref(false)
const list = ref([])
const dialogVisible = ref(false)
const saving = ref(false)
const formRef = ref()
const form = reactive({ username: '', display_name: '', password: '', role: 'agent' })

const rules = {
  username: [{ required: true, message: '请输入登录名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}
function roleText(r) {
  return { admin: '管理员', reviewer: '审核员', agent: '客服' }[r] || r
}
function roleTag(r) {
  return { admin: 'danger', reviewer: 'warning', agent: 'success' }[r] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const res = await getUsers()
    list.value = res.list
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, { username: '', display_name: '', password: '', role: 'agent' })
  dialogVisible.value = true
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      await createUser({ ...form })
      ElMessage.success('用户已创建')
      dialogVisible.value = false
      loadData()
    } finally {
      saving.value = false
    }
  })
}

async function onToggle(row, val) {
  try {
    await toggleUserActive(row.id, val)
    row.is_active = val
    ElMessage.success(val ? '已启用' : '已禁用')
  } catch {
    /* ignore */
  }
}

onMounted(loadData)
</script>

<style scoped>
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}
.avatar {
  background: var(--brand-gradient);
  color: #fff;
  font-size: 12px;
}
.uname {
  font-weight: 600;
  font-size: 14px;
}
.uid {
  color: #9aa0b0;
}
</style>
