<template>
  <div class="login-page">
    <!-- 左侧品牌区 -->
    <div class="brand-panel">
      <div class="brand-inner">
        <div class="brand-badge">🛍️ 商城后台</div>
        <h1>智能客服<br />运营与退款审核平台</h1>
        <p class="brand-desc">
          基于 LangGraph 的智能客服 Agent，覆盖商品搜索、订单物流查询、评论洞察与退款审核，
          写操作强制人工复核，安全可控。
        </p>
        <div class="feature-list">
          <div class="feature"><el-icon><ChatDotRound /></el-icon> 自然语言多轮对话</div>
          <div class="feature"><el-icon><Search /></el-icon> 商品 / 订单 / 评论只读检索</div>
          <div class="feature"><el-icon><Tickets /></el-icon> 退款审核人工兜底</div>
          <div class="feature"><el-icon><Reading /></el-icon> RAG 知识库问答</div>
        </div>
        <div class="brand-foot">© 2026 Mall Ops · Demo Environment</div>
      </div>
      <div class="glow glow-1"></div>
      <div class="glow glow-2"></div>
    </div>

    <!-- 右侧登录表单 -->
    <div class="form-panel">
      <div class="form-card">
        <h2>欢迎登录</h2>
        <p class="form-sub">请使用您的账号登录商城后台</p>

        <el-form ref="formRef" :model="form" :rules="rules" @submit.prevent="onSubmit">
          <el-form-item prop="username">
            <el-input v-model="form.username" size="large" placeholder="用户名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="密码"
              :prefix-icon="Lock"
              @keyup.enter="onSubmit"
            />
          </el-form-item>
          <el-button
            type="primary"
            size="large"
            class="submit-btn"
            :loading="loading"
            @click="onSubmit"
          >
            登 录
          </el-button>
        </el-form>

        <div class="demo-accounts">
          <div class="demo-title">演示账号（点击快速填充）</div>
          <div class="demo-grid">
            <div
              v-for="acc in demoAccounts"
              :key="acc.username"
              class="demo-item"
              @click="fillAccount(acc)"
            >
              <el-tag :type="acc.tag" size="small" effect="light">{{ acc.roleLabel }}</el-tag>
              <span class="mono">{{ acc.username }}</span>
              <span class="muted">/ {{ acc.password }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { defaultRouteForRole } from '@/router'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const demoAccounts = [
  { username: 'admin', password: 'admin123', roleLabel: '管理员', tag: 'danger' },
  { username: 'kefu', password: 'kefu123', roleLabel: '客服', tag: 'success' },
  { username: 'reviewer', password: 'review123', roleLabel: '审核员', tag: 'warning' }
]

function fillAccount(acc) {
  form.username = acc.username
  form.password = acc.password
}

async function onSubmit() {
  if (loading.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    try {
      const user = await auth.login({ ...form })
      console.log(user,route.query.redirect)
      ElMessage.success(`欢迎回来，${user.display_name || user.username}`)
      const redirect = route.query.redirect
      router.replace(redirect || defaultRouteForRole(user.role))
    } catch (e) {
      // 错误已在拦截器 / mock 中提示
    } finally {
      loading.value = false
    }
  })
}
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  background: #fff;
}

.brand-panel {
  flex: 1.1;
  position: relative;
  background: var(--brand-gradient);
  color: #fff;
  display: flex;
  align-items: center;
  padding: 0 7vw;
  overflow: hidden;
}
.brand-inner {
  position: relative;
  z-index: 2;
  max-width: 460px;
}
.brand-badge {
  display: inline-block;
  padding: 6px 14px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.16);
  font-size: 13px;
  margin-bottom: 26px;
  backdrop-filter: blur(6px);
}
.brand-inner h1 {
  font-size: 40px;
  line-height: 1.25;
  margin: 0 0 20px;
  font-weight: 800;
  letter-spacing: 1px;
}
.brand-desc {
  font-size: 14.5px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.82);
  margin-bottom: 30px;
}
.feature-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.feature {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13.5px;
  color: rgba(255, 255, 255, 0.92);
  background: rgba(255, 255, 255, 0.1);
  padding: 12px 14px;
  border-radius: 12px;
  backdrop-filter: blur(6px);
}
.brand-foot {
  margin-top: 48px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.55);
}
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  opacity: 0.5;
}
.glow-1 {
  width: 360px;
  height: 360px;
  background: #a855f7;
  top: -120px;
  right: -80px;
}
.glow-2 {
  width: 300px;
  height: 300px;
  background: #6366f1;
  bottom: -120px;
  left: -60px;
}

.form-panel {
  flex: 0.9;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: #fafbff;
}
.form-card {
  width: 100%;
  max-width: 380px;
}
.form-card h2 {
  font-size: 28px;
  margin: 0 0 8px;
}
.form-sub {
  color: var(--text-muted);
  margin: 0 0 30px;
  font-size: 14px;
}
.submit-btn {
  width: 100%;
  height: 46px;
  font-size: 16px;
  letter-spacing: 4px;
  border: none;
  background: var(--brand-gradient);
  margin-top: 6px;
}
.submit-btn:hover {
  opacity: 0.92;
}
.demo-accounts {
  margin-top: 30px;
  border-top: 1px dashed #e3e5ee;
  padding-top: 20px;
}
.demo-title {
  font-size: 12.5px;
  color: var(--text-muted);
  margin-bottom: 12px;
}
.demo-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.demo-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 10px;
  background: #fff;
  border: 1px solid #edeef4;
  cursor: pointer;
  transition: all 0.15s;
  font-size: 13px;
}
.demo-item:hover {
  border-color: var(--brand-primary-light);
  box-shadow: 0 4px 14px rgba(79, 70, 229, 0.12);
  transform: translateY(-1px);
}

@media (max-width: 900px) {
  .brand-panel {
    display: none;
  }
  .form-panel {
    flex: 1;
  }
}
</style>
