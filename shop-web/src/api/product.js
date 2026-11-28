import request from './request'

/**
 * 商品管理接口
 */

// 商品列表（分页 + 关键词模糊搜索）
export function getProducts(params) {
  return request({ url: '/products', method: 'get', params })
  // return mockGetProducts(params)
}
 
// 商品详情
export function getProduct(productId) {
  return request({ url: `/products/${productId}`, method: 'get' })
}

// 新增商品
export function createProduct(data) {
  return request({ url: '/products', method: 'post', data })
  // return mockCreateProduct(data)
}

// 更新商品
export function updateProduct(productId, data) {
  return request({ url: `/products/${productId}`, method: 'put', data })
  // return mockUpdateProduct(productId, data)
}

// 删除商品
export function deleteProduct(productId) {
  return request({ url: `/products/${productId}`, method: 'delete' })
  // return mockDeleteProduct(productId)
}
