import request from './request'

/**
 * 退款审核工作台接口（需 reviewer / admin 角色）
 */

// 退款审核列表（可按 status 过滤：pending / pending_manual / approved / rejected）
export function getRefundReviews(params) {
  return request({ url: '/refund-reviews', method: 'get', params })
}

// 通过审核（后端会调用退款服务执行实际退款）
export function approveRefund(id, data) {
  return request({ url: `/refund-reviews/${id}/approve`, method: 'post', data })
}

// 拒绝审核
export function rejectRefund(id, data) {
  return request({ url: `/refund-reviews/${id}/reject`, method: 'post', data })
}
