import request from './request'
import { mockChat } from '@/mock/api'

/**
 * 智能客服对话接口
 */

// 发送消息给 Agent
// 请求体：{ message: string, session_id?: string }
// 返回：{ reply, session_id, intent, references?, refund_review? }
export function sendMessage(data) {
  return request({ url: '/chat/send-message', method: 'post', data })
  // return mockChat(data)
}
export function getSessionMessages(sessionId,user_id) {
  return request({ url: `/chat/history?session_id=${sessionId}&user_id=${user_id}`, method: 'get' })
}
