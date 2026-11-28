import request from './request'
import { mockGetOrders, mockGetOrder } from '@/mock/api'

/**
 * 订单管理接口
 */

// 订单列表（分页 + 状态/关键词筛选）
export function getOrders(params) {
  return request({ url: '/orders', method: 'get', params })
  // return mockGetOrders(params)
}

// 订单详情（含实时物流）
export function getOrder(orderId) {
  return request({ url: `/orders/${orderId}`, method: 'get' })
  // return mockGetOrder(orderId)
}
