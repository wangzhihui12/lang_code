import { defineStore } from 'pinia'
import { login as loginApi, getProfile, logout as logoutApi } from '@/api/auth'

function readJSON(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || 'null')
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('shop_token') || '',
    refreshToken: localStorage.getItem('shop_refresh_token') || '',
    user: readJSON('shop_user'),
    userId: localStorage.getItem('shop_user_id') || ''
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    role: (state) => state.user?.role || '',
    roleLabel: (state) => {
      const map = { admin: '管理员', reviewer: '审核员', agent: '客服' }
      return map[state.user?.role] || '未知'
    },
    // 当前用户可访问的路由角色集合
    allowedRoles: (state) => state.user?.role || ''
  },

  actions: {
    async login(payload) {
      const res = await loginApi(payload)
      console.log(res,'111')
      this.token = res.access_token
      this.refreshToken = res.refresh_token || ''
      localStorage.setItem('shop_token', this.token)
      if (this.refreshToken) {
        localStorage.setItem('shop_refresh_token', this.refreshToken)
      }
     
      // 登录后拉取用户信息（mock 中已随 token 返回 user）
      if (res.user) {
        this.user = res.user
      } else {
        this.user = await getProfile()
      }
      localStorage.setItem('shop_user', JSON.stringify(this.user))
      // 缓存 user_id，供聊天等接口使用
      this.userId = this.user?.id || ''
      if (this.userId) localStorage.setItem('shop_user_id', this.userId)
      return this.user
    },

    async fetchProfile() {
      const user = await getProfile()
      this.user = user
      localStorage.setItem('shop_user', JSON.stringify(user))
      this.userId = user?.id || ''
      if (this.userId) localStorage.setItem('shop_user_id', this.userId)
      return user
    },

    async logout() {
      try {
        await logoutApi(this.refreshToken)
      } catch {
        // 忽略登出接口错误
      }
      this.token = ''
      this.refreshToken = ''
      this.user = null
      this.userId = ''
      localStorage.removeItem('shop_token')
      localStorage.removeItem('shop_refresh_token')
      localStorage.removeItem('shop_user')
      localStorage.removeItem('shop_user_id')
    }
  }
})
