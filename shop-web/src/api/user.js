import request from './request'

/**
 * 用户与权限管理接口（需 admin 角色）
 */

// 用户列表（分页）
export function getUsers() {
  return request({ url: '/auth/users', method: 'get' })
}

// 新增用户
export function createUser(data) {
  return request({ url: '/auth/users', method: 'post', data })
}

// 启用 / 禁用用户
export function toggleUserActive(id, isActive) {
  return request({
    url: `/auth/users/${id}`,
    method: 'patch',
    data: { is_active: isActive }
  })
}
