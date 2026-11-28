import request from './request'

/**
 * 知识库管理接口（文档 -> 知识块 -> 向量）
 */

// 文档列表（可按关键词 / 空间过滤）
export function getKnowledgeDocuments(params) {
  return request({ url: '/knowledge/documents', method: 'get', params })
}

// 文档详情（含所有知识块及其向量化状态）
export function getKnowledgeDocument(id) {
  return request({ url: `/knowledge/documents/${id}`, method: 'get' })
}

// 上传文档（txt / md / pdf / docx），后端自动解析并切分
export function uploadKnowledgeDocument(formData) {
  return request({
    url: '/knowledge/documents',
    method: 'post',
    data: formData,
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// 删除文档（级联删除其知识块与向量）
export function deleteKnowledgeDocument(id) {
  return request({ url: `/knowledge/documents/${id}`, method: 'delete' })
}

// 手动录入一个知识片段（后端会建成 1 个文档 + 1 个知识块）
export function createKnowledgeFragment(data) {
  return request({ url: '/knowledge/fragments', method: 'post', data })
}
