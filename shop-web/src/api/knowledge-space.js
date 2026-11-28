import request from './request'
import {
  mockGetKnowledgeSpaces,
  mockCreateKnowledgeSpace,
  mockUpdateKnowledgeSpace,
  mockDeleteKnowledgeSpace
} from '@/mock/api'

/**
 * 知识空间管理接口（空间即文档所属的集合/分类）
 */

// 知识空间列表
export function getKnowledgeSpaces(params) {
  return request({ url: '/knowledge-spaces/all', method: 'get', params })
  // return mockGetKnowledgeSpaces(params)
}

// 新建空间
export function createKnowledgeSpace(data) {
  return request({ url: '/knowledge-spaces', method: 'post', data })
  // return mockCreateKnowledgeSpace(data)
}

// 编辑空间
export function updateKnowledgeSpace(id, data) {
  return request({ url: `/knowledge-spaces/${id}`, method: 'put', data })
  // return mockUpdateKnowledgeSpace(id, data)
}

// 删除空间
export function deleteKnowledgeSpace(id) {
  return request({ url: `/knowledge-spaces/${id}`, method: 'delete' })
  // return mockDeleteKnowledgeSpace(id)
}
