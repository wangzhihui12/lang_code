import request from './request'

/**
 * 认证相关接口
 */

// 登录（OAuth2 Password Flow）
export function login(data) {
  return request({ url: '/auth/login', method: 'post', data })
}

// 获取当前登录用户信息
export function getProfile() {
  return request({ url: '/auth/me', method: 'get' })
}

// 刷新 Access Token
export function refreshToken(token) {
  return request({ url: '/auth/refresh', method: 'post', data: { refresh_token: token } })
}

// 登出
export function logout(token) {
  return request({ url: '/auth/logout', method: 'post', data: { refresh_token: token } })
}
