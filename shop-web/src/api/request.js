import axios from 'axios'
import { ElMessage } from 'element-plus'

/**
 * 统一的 axios 实例。
 * - baseURL 来自 .env 的 VITE_API_BASE_URL（默认 /api，由 vite proxy 转发到后端）
 * - 请求拦截器自动携带 JWT
 * - 响应拦截器统一处理错误
 *
 * 说明：当前所有接口默认走 mock（见各 api 模块），
 * 待后端就绪后，把对应接口里的 request(...) 注释取消即可。
 */
const service = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 30000
})

service.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('shop_token')
    if (token) {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

service.interceptors.response.use(
  (response) => {
    // 直接返回后端 data 主体
    return response.data.data
  },
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail || error.message || '请求失败'

    if (status === 401) {
      localStorage.removeItem('shop_token')
      localStorage.removeItem('shop_refresh_token')
      localStorage.removeItem('shop_user')
      ElMessage.error('登录已过期，请重新登录')
      // 使用 hash 路由，直接跳转登录页
      if (!window.location.hash.includes('/login')) {
        window.location.hash = '#/login'
      }
    } else {
      ElMessage.error(detail)
    }
    return Promise.reject(error)
  }
)

export default service
