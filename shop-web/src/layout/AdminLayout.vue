<template>
  <el-container class="admin-shell">
    <el-aside :width="collapsed ? '68px' : '236px'" class="sidebar">
      <div class="brand" :class="{ mini: collapsed }">
        <div class="brand-logo">🛍️</div>
        <div v-show="!collapsed" class="brand-text">
          <div class="brand-name">商城后台</div>
          <div class="brand-sub">智能客服系统</div>
        </div>
      </div>

      <el-scrollbar class="menu-scroll">
        <el-menu
          :default-active="activeMenu"
          :collapse="collapsed"
          :collapse-transition="false"
          background-color="transparent"
          text-color="#c7cbe0"
          active-text-color="#ffffff"
          router
        >
          <template v-for="group in visibleMenu" :key="group.title">
            <el-menu-item-group v-if="!collapsed">
              <template #title>
                <span class="menu-group-title">{{ group.title }}</span>
              </template>
            </el-menu-item-group>
            <el-menu-item v-for="item in group.items" :key="item.path" :index="item.path">
              <el-icon><component :is="item.icon" /></el-icon>
              <template #title>{{ item.title }}</template>
            </el-menu-item>
          </template>
        </el-menu>
      </el-scrollbar>

      <div class="sidebar-footer" v-show="!collapsed">
        <span class="dot"></span> 演示环境 · Mock 数据
      </div>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <div class="topbar-left">
          <el-icon class="collapse-btn" @click="collapsed = !collapsed">
            <Fold v-if="!collapsed" />
            <Expand v-else />
          </el-icon>
          <div class="crumb">
            <span class="crumb-home">首页</span>
            <el-icon><ArrowRight /></el-icon>
            <span class="crumb-current">{{ route.meta.title }}</span>
          </div>
        </div>

        <div class="topbar-right">
          <el-tag :type="roleTagType" effect="light" round>{{ auth.roleLabel }}</el-tag>
          <el-dropdown trigger="click" @command="onCommand">
            <div class="user-chip">
              <el-avatar :size="30" class="user-avatar">{{ avatarText }}</el-avatar>
              <span class="user-name">{{ auth.user?.display_name || auth.user?.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <span class="mono">{{ auth.user?.id }}</span>
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-area">
        <router-view v-slot="{ Component }">
          <transition name="fade-slide" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const collapsed = ref(false)

const menuConfig = [
  {
    title: '概览',
    items: [{ path: '/dashboard', title: '控制台', icon: 'Odometer', roles: ['admin', 'agent', 'reviewer'] }]
  },
  {
    title: '客服工作',
    items: [
      { path: '/chat', title: '智能客服', icon: 'ChatDotRound', roles: ['admin', 'agent'] },
      { path: '/refunds', title: '退款审核', icon: 'Tickets', roles: ['admin', 'reviewer'] },
      { path: '/sessions', title: '会话记录', icon: 'ChatLineSquare', roles: ['admin', 'reviewer'] }
    ]
  },
  {
    title: '商城数据',
    items: [
      { path: '/products', title: '商品管理', icon: 'Goods', roles: ['admin', 'agent'] },
      { path: '/orders', title: '订单管理', icon: 'List', roles: ['admin', 'agent'] },
      { path: '/reviews', title: '评论管理', icon: 'ChatSquare', roles: ['admin', 'agent'] }
    ]
  },
  {
    title: '系统',
    items: [
      { path: '/knowledge', title: '知识库', icon: 'Reading', roles: ['admin'] },
      { path: '/knowledge-spaces', title: '知识空间', icon: 'Collection', roles: ['admin'] },
      { path: '/users', title: '用户与权限', icon: 'UserFilled', roles: ['admin'] }
    ]
  }
]

const visibleMenu = computed(() =>
  menuConfig
    .map((g) => ({
      ...g,
      items: g.items.filter((i) => i.roles.includes(auth.role))
    }))
    .filter((g) => g.items.length > 0)
)

const activeMenu = computed(() => route.path)
const avatarText = computed(() => {
  const name = auth.user?.display_name || auth.user?.username || '?'
  return name.slice(-2)
})
const roleTagType = computed(() => {
  const map = { admin: 'danger', reviewer: 'warning', agent: 'success' }
  return map[auth.role] || 'info'
})

async function onCommand(cmd) {
  if (cmd === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
        confirmButtonText: '退出',
        cancelButtonText: '取消',
        type: 'warning'
      })
      await auth.logout()
      ElMessage.success('已退出登录')
      router.replace('/login')
    } catch {
      /* 取消 */
    }
  }
}
</script>

<style scoped>
.admin-shell {
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  background: linear-gradient(180deg, #1b1f33 0%, #232a45 100%);
  transition: width 0.22s ease;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 20px 16px;
  height: 72px;
}
.brand.mini {
  justify-content: center;
  padding: 20px 0 16px;
}
.brand-logo {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: var(--brand-gradient);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  box-shadow: 0 6px 16px rgba(124, 58, 237, 0.45);
}
.brand-name {
  color: #fff;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 0.5px;
}
.brand-sub {
  color: #8b90a8;
  font-size: 11px;
  margin-top: 2px;
}

.menu-scroll {
  flex: 1;
}
.menu-scroll :deep(.el-scrollbar__view) {
  padding: 6px 10px 20px;
}
.menu-group-title {
  color: #6b7192;
  font-size: 11px;
  letter-spacing: 1px;
  padding-left: 12px;
}
:deep(.el-menu-item) {
  border-radius: 10px;
  margin: 3px 0;
  height: 44px;
}
:deep(.el-menu-item.is-active) {
  background: var(--brand-gradient);
  box-shadow: 0 6px 16px rgba(79, 70, 229, 0.4);
}
:deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.06);
}
:deep(.el-menu-item-group__title) {
  padding: 14px 0 6px;
}
.sidebar-footer {
  padding: 14px 22px;
  color: #6b7192;
  font-size: 11px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.sidebar-footer .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 8px #22c55e;
}

.topbar {
  height: 64px;
  background: #fff;
  border-bottom: 1px solid #eef0f6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: #555b6e;
}
.crumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #9aa0b0;
}
.crumb-current {
  color: #1f2430;
  font-weight: 600;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.user-chip {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 10px;
  transition: background 0.15s;
}
.user-chip:hover {
  background: #f4f5fb;
}
.user-avatar {
  background: var(--brand-gradient);
  color: #fff;
  font-size: 12px;
}
.user-name {
  font-size: 14px;
  color: #333;
}

.main-area {
  background: var(--page-bg);
  padding: 22px 24px;
  overflow-y: auto;
  height: calc(100vh - 64px);
}
</style>
