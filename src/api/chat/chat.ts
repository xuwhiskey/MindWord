import { Result } from '@/request/Result'
import {
  get,
  post,
  postStream,
  del,
  put,
} from '@/request/chat/index'
import { type ChatProfile } from '@/api/type/chat'
import { type Ref } from 'vue'
import type { LoginRequest } from '@/api/type/user'

// 辅助函数：安全获取 ID 字符串
const getChatIdStr = (chat_id: any): string => {
  if (!chat_id) return ''
  if (chat_id === 'new') return ''
  if (typeof chat_id === 'object') {
    return chat_id.id || ''
  }
  return String(chat_id)
}

/**
 * 打开调试/初始化获取会话列表
 */
const open = (loading?: Ref<boolean>): Promise<Result<any>> => {
  return get('/chat/historical_conversation', { current_page: 1, page_size: 20 }, loading)
}

/**
 * 创建新的聊天会话
 */
const createChatSession = (data?: any, loading?: Ref<boolean>): Promise<Result<string>> => {
  return post('/chat/sessions', data || {}, {}, loading)
}

/**
 * 发送对话消息 (流式)
 * 修正：支持空 ID (自动新建) 并强制走 /chat/stream
 */
const chat = (chat_id: string | { id: string }, data: any): Promise<any> => {
  // 1. 解析 ID
  let chatIdStr = '';
  if (typeof chat_id === 'object' && chat_id !== null) {
    chatIdStr = chat_id.id || '';
  } else {
    chatIdStr = String(chat_id);
  }

  // 2. 关键修正：如果是 'new'，强制为空字符串，让后端创建新会话
  if (chatIdStr === 'new') {
    chatIdStr = '';
  }

  const requestData = {
    ...data,
    session_id: chatIdStr // 传空字符串 = 新建会话
  };

  // 3. 始终请求流式接口
  return postStream('/chat/stream', requestData)
}

/**
 * 获取聊天配置
 */
const chatProfile = (
  accessToken: string,
  loading?: Ref<boolean>,
): Promise<Result<ChatProfile>> => {
  return get('/chat/profile', {}, loading)
}

const anonymousAuthentication = (accessToken: string, loading?: Ref<boolean>): Promise<Result<any>> => {
  return post('/user/login', { username: 'anonymous', password: accessToken }, {}, loading)
}

const passwordAuthentication = (accessToken: string, password: string, loading?: Ref<boolean>): Promise<Result<any>> => {
  return post('/user/login', { username: accessToken, password: password }, {}, loading)
}

const applicationProfile = (loading?: Ref<boolean>): Promise<Result<any>> => {
  return get('/chat/profile', {}, loading)
}

const login = (accessToken: string, request: LoginRequest, loading?: Ref<boolean>): Promise<Result<any>> => {
  return post('/user/login', request, {}, loading)
}

const pageChat = (current_page: number, page_size: number, loading?: Ref<boolean>): Promise<Result<any>> => {
  return get('/chat/historical_conversation', { current_page, page_size }, loading)
}

const pageChatRecord = (chat_id: string | { id: string }, current_page: number, page_size: number, loading?: Ref<boolean>): Promise<Result<any>> => {
  const chatIdStr = getChatIdStr(chat_id);
  // 防止 url 中出现 undefined
  if (!chatIdStr || chatIdStr === 'new') return Promise.resolve({ data: { records: [], total: 0 } } as any);
  
  return get(`/chat/historical_conversation_record/${encodeURIComponent(chatIdStr)}`, { current_page, page_size }, loading)
}

const getChatRecord = (chat_id: string | { id: string }, chat_record_id: string, loading?: Ref<boolean>): Promise<Result<any>> => {
  const chatIdStr = getChatIdStr(chat_id);
  return get(`/chat/sessions/${encodeURIComponent(chatIdStr)}/messages/${chat_record_id}`, {}, loading)
}

/**
 * 删除聊天会话
 */
const deleteChat = (chat_id: string | { id: string }, loading?: Ref<boolean>): Promise<Result<any>> => {
  const chatIdStr = getChatIdStr(chat_id);
  return del(`/chat/historical_conversation/${encodeURIComponent(chatIdStr)}`, {})
}

/**
 * 清空所有聊天
 */
const clearChat = (loading?: Ref<boolean>): Promise<Result<any>> => {
  return del('/chat/historical_conversation/clear', {})
}

const modifyChat = (chat_id: string | { id: string }, data: any, loading?: Ref<boolean>): Promise<Result<any>> => {
  const chatIdStr = getChatIdStr(chat_id);
  return put(`/chat/sessions/${encodeURIComponent(chatIdStr)}`, data, {}, loading)
}

const postUploadFile = (file: any, sourceId: string, resourceType: string, loading?: Ref<boolean>): Promise<Result<any>> => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('source_id', sourceId)
  formData.append('resource_type', resourceType)
  return post('/oss/chat-file', formData, {}, loading)
}

const vote = (chat_id: string, chat_record_id: string, vote_status: string, loading?: Ref<boolean>): Promise<Result<boolean>> => {
  return post('/chat/vote', {chat_id, chat_record_id, vote_status}, {}, loading)
}

const logout = (loading?: Ref<boolean>) => post('/user/logout', {}, {}, loading)
const getCaptcha = (loading?: Ref<boolean>) => get('/chat/captcha', {}, loading)
const getChatUserProfile = (loading?: Ref<boolean>) => get('/chat/profile', {}, loading)
const textToSpeech = (data: any, loading?: Ref<boolean>) => post('/chat/text_to_speech', data, {}, loading)
const speechToText = (data: any, loading?: Ref<boolean>) => post('/chat/speech_to_text', data, {}, loading)

export {
  open, createChatSession, chat, chatProfile, anonymousAuthentication, passwordAuthentication, applicationProfile,
  login, pageChat, pageChatRecord, getChatRecord, deleteChat, clearChat, modifyChat, postUploadFile,
  vote, logout, getCaptcha, getChatUserProfile, textToSpeech, speechToText
}