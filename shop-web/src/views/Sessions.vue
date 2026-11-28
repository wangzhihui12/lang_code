<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">会话记录</h3>
        <p class="page-subtitle">查看智能客服与用户的完整对话，便于退款审核追溯</p>
      </div>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索会话标题 / 会话ID / 内容"
        :prefix-icon="Search"
        clearable
        style="width: 320px"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-button type="primary" plain @click="loadData">搜索</el-button>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="title" label="会话标题" min-width="200" show-overflow-tooltip />
      <el-table-column prop="session_id" label="会话ID" width="200">
        <template #default="{ row }"><span class="mono">{{ row.session_id }}</span></template>
      </el-table-column>
      <el-table-column prop="user_id" label="用户ID" width="150">
        <template #default="{ row }"><span class="mono">{{ row.user_id }}</span></template>
      </el-table-column>
      <el-table-column prop="message_count" label="消息数" width="100">
        <template #default="{ row }">
          <el-tag size="small" effect="plain">{{ row.message_count }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="last_message" label="最后一条消息" min-width="220" show-overflow-tooltip />
      <el-table-column label="更新时间" width="170">
        <template #default="{ row }">{{ formatTime(row.updated_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="110" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openDetail(row)">查看对话</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!loading && list.length === 0" description="暂无会话记录" />

    <el-drawer v-model="drawerVisible" :title="`会话记录 · ${current?.session_id || ''}`" size="500px">
      <div v-loading="msgLoading" class="dialog-body">
        <div v-for="(m, i) in messages" :key="i" class="dialog-msg" :class="m.role">
          <div class="dialog-meta">
            <span class="role">{{ m.role === 'user' ? '用户' : 'Agent' }}</span>
            <span class="time">{{ formatTime(m.created_at) }}</span>
          </div>
          <div class="dialog-bubble">{{ m.content }}</div>
        </div>
        <el-empty v-if="!msgLoading && messages.length === 0" description="暂无对话内容" />
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { getSessions, getSessionMessages } from '@/api/session'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const loading = ref(false)
const list = ref([])
const keyword = ref('')

const drawerVisible = ref(false)
const current = ref(null)
const messages = ref([])
const msgLoading = ref(false)

function formatTime(t) {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN', { hour12: false })
}

async function loadData() {
  loading.value = true
  try {
    const res = await getSessions({ keyword: keyword.value })
    
    list.value = res
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  loadData()
}

async function openDetail(row) {
  current.value = row
  drawerVisible.value = true
  messages.value = []
  msgLoading.value = true
  try {
    const user_id = auth.userId || auth.user?.id || ''
    const res = await getSessionMessages(row.session_id,user_id)
    messages.value = res.messages
  } finally {
    msgLoading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.dialog-body {
  min-height: 200px;
}
.dialog-msg {
  margin-bottom: 18px;
}
.dialog-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}
.dialog-msg.assistant .role {
  color: #0ea5e9;
}
.role {
  font-size: 12px;
  font-weight: 700;
  color: var(--brand-primary);
}
.time {
  font-size: 11px;
  color: #b0b4c4;
}
.dialog-bubble {
  background: #f7f8fc;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 13px;
  line-height: 1.7;
  white-space: pre-wrap;
  color: #444a5c;
}
.dialog-msg.assistant .dialog-bubble {
  background: #f0f9ff;
}
</style>
