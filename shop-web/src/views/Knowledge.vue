<template>
  <div class="page-card">
    <div class="page-header">
      <div>
        <h3 class="page-title">知识库管理</h3>
        <p class="page-subtitle">上传 PDF / DOCX / TXT / MD 文档，后端自动切分为知识块，再由定时任务向量化供 RAG 检索</p>
      </div>
      <div class="header-actions">
        <el-button :icon="EditPen" @click="openFragment">新增片段</el-button>
        <el-button type="primary" :icon="Upload" @click="openUpload">上传文档</el-button>
      </div>
    </div>

    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索标题 / 来源文件"
        :prefix-icon="Search"
        clearable
        style="width: 300px"
        @keyup.enter="loadData"
        @clear="loadData"
      />
      <el-select v-model="spaceFilter" placeholder="所属空间" clearable style="width: 160px" @change="loadData">
        <el-option v-for="s in spaces" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
      <el-button type="primary" plain @click="loadData">搜索</el-button>
      <el-button @click="resetSearch">重置</el-button>
    </div>

    <el-table :data="list" v-loading="loading" size="large" stripe>
      <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
      <el-table-column label="来源" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          <el-icon><Document /></el-icon> {{ row.source }}
        </template>
      </el-table-column>
      <el-table-column label="类型" width="90">
        <template #default="{ row }">
          <el-tag size="small" effect="plain">{{ typeLabel(row.source_type) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="块数" width="80" align="center" />
      <el-table-column label="向量化" width="120" align="center">
        <template #default="{ row }">
          <el-tag :type="row.embedded_chunk_count >= row.chunk_count ? 'success' : 'warning'" effect="light" size="small">
            {{ row.embedded_chunk_count }} / {{ row.chunk_count }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" effect="light" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openDetail(row)">知识块</el-button>
          <el-button text type="danger" size="small" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 上传文档 -->
    <el-dialog v-model="uploadVisible" title="上传文档" width="560px">
      <el-form label-width="90px">
        <el-form-item label="所属空间">
          <el-select v-model="uploadForm.space_id" placeholder="请选择知识空间" clearable style="width: 100%">
            <el-option v-for="s in spaces" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="uploadForm.title" placeholder="留空则使用文件名" />
        </el-form-item>
        <el-form-item label="文件">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            :on-change="onFileChange"
            :on-remove="onFileRemove"
            accept=".txt,.md,.pdf,.docx"
            drag
            style="width: 100%"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">将文件拖到此处，或<em>点击选择</em></div>
            <template #tip>
              <div class="el-upload__tip">支持 .txt / .md / .pdf / .docx</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="onUpload">开始上传</el-button>
      </template>
    </el-dialog>

    <!-- 手动新增片段 -->
    <el-dialog v-model="fragmentVisible" title="新增知识片段" width="560px">
      <el-form label-width="90px">
        <el-form-item label="所属空间">
          <el-select v-model="fragmentForm.space_id" placeholder="请选择知识空间" clearable style="width: 100%">
            <el-option v-for="s in spaces" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="来源">
          <el-input v-model="fragmentForm.source" placeholder="如 退款政策.md" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="fragmentForm.content" type="textarea" :rows="5" placeholder="请输入知识片段内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="fragmentVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="onSaveFragment">保存</el-button>
      </template>
    </el-dialog>

    <!-- 知识块详情 -->
    <el-drawer v-model="drawerVisible" title="知识块" size="520px">
      <template v-if="current">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="标题">{{ current.document.title }}</el-descriptions-item>
          <el-descriptions-item label="来源">{{ current.document.source }}</el-descriptions-item>
          <el-descriptions-item label="块数">{{ current.document.chunk_count }}</el-descriptions-item>
        </el-descriptions>
        <div class="chunk-list">
          <div class="chunk-item" v-for="c in current.chunks" :key="c.id">
            <div class="chunk-head">
              <span class="mono">#{{ c.chunk_index }}</span>
              <el-tag size="small" :type="chunkStatusType(c.embedding_status)" effect="light">
                {{ chunkStatusLabel(c.embedding_status) }}
              </el-tag>
              <span class="chunk-count">{{ c.char_count }} 字</span>
            </div>
            <p class="chunk-content">{{ c.content }}</p>
          </div>
          <el-empty v-if="!current.chunks.length" description="暂无知识块" />
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Document, Upload, UploadFilled, EditPen } from '@element-plus/icons-vue'
import {
  getKnowledgeDocuments,
  getKnowledgeDocument,
  uploadKnowledgeDocument,
  deleteKnowledgeDocument,
  createKnowledgeFragment
} from '@/api/knowledge'
import { getKnowledgeSpaces } from '@/api/knowledge-space'

const loading = ref(false)
const list = ref([])
const keyword = ref('')
const spaceFilter = ref('')
const spaces = ref([])

const uploadVisible = ref(false)
const uploading = ref(false)
const uploadRef = ref()
const uploadForm = reactive({ space_id: '', title: '' })
const pickedFile = ref(null)

const fragmentVisible = ref(false)
const saving = ref(false)
const fragmentForm = reactive({ space_id: '', source: '', content: '' })

const drawerVisible = ref(false)
const current = ref(null)

function formatTime(t) {
  return t ? new Date(t).toLocaleString('zh-CN', { hour12: false }) : '-'
}
function typeLabel(t) {
  return { manual: '手动', txt: 'TXT', markdown: 'MD', pdf: 'PDF', docx: 'DOCX' }[t] || t
}
function statusLabel(s) {
  return { ready: '已切分', parsing: '解析中', pending: '待处理', failed: '失败' }[s] || s
}
function statusType(s) {
  return { ready: 'success', failed: 'danger', parsing: 'warning', pending: 'info' }[s] || 'info'
}
function chunkStatusLabel(s) {
  return { pending: '待向量化', processing: '处理中', embedded: '已向量化', failed: '失败' }[s] || s
}
function chunkStatusType(s) {
  return { embedded: 'success', failed: 'danger', processing: 'warning', pending: 'info' }[s] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const [dRes, sRes] = await Promise.all([
      getKnowledgeDocuments({ keyword: keyword.value, space_id: spaceFilter.value }),
      getKnowledgeSpaces()
    ])
    list.value = dRes.list || dRes
    spaces.value = sRes.list || sRes
  } finally {
    loading.value = false
  }
}

function resetSearch() {
  keyword.value = ''
  spaceFilter.value = ''
  loadData()
}

function openUpload() {
  uploadForm.space_id = ''
  uploadForm.title = ''
  pickedFile.value = null
  uploadRef.value?.clearFiles()
  uploadVisible.value = true
}

function onFileChange(file) {
  pickedFile.value = file.raw
}
function onFileRemove() {
  pickedFile.value = null
}

async function onUpload() {
  if (!pickedFile.value) {
    ElMessage.warning('请选择要上传的文件')
    return
  }
  const fd = new FormData()
  fd.append('file', pickedFile.value)
  if (uploadForm.space_id) fd.append('space_id', uploadForm.space_id)
  if (uploadForm.title) fd.append('title', uploadForm.title)
  uploading.value = true
  try {
    const detail = await uploadKnowledgeDocument(fd)
    if (detail.document.status === 'failed') {
      ElMessage.error(`解析失败：${detail.document.error_message || '未知错误'}`)
    } else {
      ElMessage.success(`上传成功，切分为 ${detail.document.chunk_count} 个知识块`)
    }
    uploadVisible.value = false
    loadData()
  } finally {
    uploading.value = false
  }
}

function openFragment() {
  Object.assign(fragmentForm, { space_id: '', source: '', content: '' })
  fragmentVisible.value = true
}

async function onSaveFragment() {
  if (!fragmentForm.content.trim()) {
    ElMessage.warning('请输入知识内容')
    return
  }
  saving.value = true
  try {
    await createKnowledgeFragment({
      content: fragmentForm.content,
      source: fragmentForm.source || '手动录入',
      space_id: fragmentForm.space_id || null
    })
    ElMessage.success('知识片段已添加')
    fragmentVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

async function openDetail(row) {
  current.value = await getKnowledgeDocument(row.id)
  drawerVisible.value = true
}

async function onDelete(row) {
  try {
    await ElMessageBox.confirm(`确定删除「${row.title}」及其 ${row.chunk_count} 个知识块吗？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
    await deleteKnowledgeDocument(row.id)
    ElMessage.success('已删除')
    loadData()
  } catch {
    /* 取消 */
  }
}

onMounted(loadData)
</script>

<style scoped>
.header-actions {
  display: flex;
  gap: 10px;
}
.chunk-list {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.chunk-item {
  border: 1px solid #eef0f6;
  border-radius: 10px;
  padding: 12px 14px;
  background: #fcfcff;
}
.chunk-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
  font-size: 12px;
  color: #9aa0b0;
}
.chunk-count {
  margin-left: auto;
}
.chunk-content {
  font-size: 13.5px;
  line-height: 1.7;
  color: #444a5c;
  margin: 0;
  white-space: pre-wrap;
}
</style>
