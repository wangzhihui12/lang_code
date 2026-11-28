import request from './request'

/**
 * 评论管理接口
 */

// 评论列表（分页 + 按商品筛选）
export function getReviews(params) {
  return request({ url: '/reviews', method: 'get', params })
}
