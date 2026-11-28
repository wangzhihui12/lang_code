import request from './request'
import { mockGetSessions } from '@/mock/api'

/**
 * 会话记录接口（需 reviewer / admin 角色）
 */

// 会话列表（暂保留 mock，会话完整列表由智能客服 Agent 模块提供）
export function getSessions(params) {
  return request({ url: `/sessions/all`, method: 'get' })
}


// 指定会话的完整对话记录
export function getSessionMessages(sessionId,user_id) {
  return request({ url: `/chat/history?session_id=${sessionId}&user_id=${user_id}`, method: 'get' })
}
