import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/',
    component: () => import('@/layout/AdminLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '控制台', icon: 'Odometer', roles: ['admin', 'agent', 'reviewer'] }
      },
      {
        path: 'chat',
        name: 'Chat',
        component: () => import('@/views/Chat.vue'),
        meta: { title: '智能客服', icon: 'ChatDotRound', roles: ['admin', 'agent'] }
      },
      {
        path: 'refunds',
        name: 'RefundReviews',
        component: () => import('@/views/RefundReviews.vue'),
        meta: { title: '退款审核', icon: 'Tickets', roles: ['admin', 'reviewer'] }
      },
      {
        path: 'sessions',
        name: 'Sessions',
        component: () => import('@/views/Sessions.vue'),
        meta: { title: '会话记录', icon: 'ChatLineSquare', roles: ['admin', 'reviewer'] }
      },
      {
        path: 'products',
        name: 'Products',
        component: () => import('@/views/Products.vue'),
        meta: { title: '商品管理', icon: 'Goods', roles: ['admin', 'agent'] }
      },
      {
        path: 'orders',
        name: 'Orders',
        component: () => import('@/views/Orders.vue'),
        meta: { title: '订单管理', icon: 'List', roles: ['admin', 'agent'] }
      },
      {
        path: 'reviews',
        name: 'Reviews',
        component: () => import('@/views/Reviews.vue'),
        meta: { title: '评论管理', icon: 'ChatSquare', roles: ['admin', 'agent'] }
      },
      {
        path: 'knowledge',
        name: 'Knowledge',
        component: () => import('@/views/Knowledge.vue'),
        meta: { title: '知识库', icon: 'Reading', roles: ['admin'] }
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/views/Users.vue'),
        meta: { title: '用户与权限', icon: 'UserFilled', roles: ['admin'] }
      },
      {
        path: 'knowledge-spaces',
        name: 'KnowledgeSpaces',
        component: () => import('@/views/KnowledgeSpaces.vue'),
        meta: { title: '知识空间', icon: 'Collection', roles: ['admin'] }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/dashboard'
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

// 根据角色返回默认落地页
export function defaultRouteForRole(role) {
  if (role === 'reviewer') return '/refunds'
  if (role === 'agent') return '/chat'
  return '/dashboard'
}

router.beforeEach((to) => {
  const auth = useAuthStore()
  document.title = to.meta.title ? `${to.meta.title} · 商城后台` : '商城后台'

  if (to.meta.public) {
    if (auth.isLoggedIn && to.name === 'Login') {
      return defaultRouteForRole(auth.role)
    }
    return true
  }

  if (!auth.isLoggedIn) {
    return { name: 'Login', query: { redirect: to.fullPath } }
  }

  const roles = to.meta.roles
  if (roles && roles.length && !roles.includes(auth.role)) {
    return defaultRouteForRole(auth.role)
  }

  return true
})

export default router
