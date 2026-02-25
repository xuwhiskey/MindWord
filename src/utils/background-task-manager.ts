import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { initSSE, destroySSE } from './sse'
import useStore from '@/stores'
// 后台任务状态接口
export interface BackgroundTask {
  id: string
  fileName: string
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'cancelled'
  statusMeta: any
  createTime: string
  lastUpdate: string
  fileInfo: {
    size: number
    type: string
    rules: any
  }
  knowledgeId: string
  workspaceId: string
}

// 任务状态统计
export interface TaskStatus {
  total: number
  pending: number
  processing: number
  completed: number
  failed: number
  tasks: BackgroundTask[]
}

// 重连配置
const RECONNECT_CONFIG = {
  maxAttempts: 3,
  interval: 5000
}

class BackgroundTaskManager {
  private static instance: BackgroundTaskManager
  private tasks = reactive<Map<string, BackgroundTask>>(new Map())
  private sseService: any = null
  private sseHandlerId: string | null = null
  private isConnected = ref(false)
  
  // 添加Vue组件更新回调
  private vueUpdateCallback: ((eventType: string, data: any) => void) | null = null

  // 单例模式
  public static getInstance(): BackgroundTaskManager {
    if (!BackgroundTaskManager.instance) {
      BackgroundTaskManager.instance = new BackgroundTaskManager()
    }
    return BackgroundTaskManager.instance
  }
  
  // 注册Vue组件更新回调
  public registerVueUpdateCallback(callback: (eventType: string, data: any) => void): void {
    this.vueUpdateCallback = callback
    console.log('📝 已注册Vue组件更新回调')
  }
  
  // 取消注册Vue组件更新回调
  public unregisterVueUpdateCallback(): void {
    this.vueUpdateCallback = null
    console.log('🗑️ 已取消注册Vue组件更新回调')
  }
  
  // 通知Vue组件更新
  private notifyVueComponent(eventType: string, data: any): void {
    if (this.vueUpdateCallback) {
      console.log(`🎯 通知Vue组件: ${eventType}`, data)
      this.vueUpdateCallback(eventType, data)
    } else {
      console.log(`ℹ️ 无Vue组件回调，跳过通知: ${eventType}`)
    }
  }

  // 初始SSE连接
  public async initSSEConnection(attempt: number = 1): Promise<void> {
    try {
      const token = localStorage.getItem('token')
      if (!token) {
        console.warn('⚠️ 未找到认证token')
        return
      }
      
      console.log('🔍 Token检查:', {
        exists: !!token,
        length: token.length,
        starts: token.substring(0, 20) + '...'
      })
      
      // 简单的token格式验证
      if (token.length < 50 || !token.includes('.')) {
        console.error('❌ Token格式可能无效')
        return
      }

      // 如果已连接且状态正常，直接返回
      if (this.sseService && this.sseService.isConnected() && this.isConnected.value) {
        console.log('✅ SSE已连接，无需重新连接')
        return
      }
      // 获取当前用户信息和认证token
      const { user } = useStore()
      const currentUser = user.userInfo
      
      console.log('👤 当前用户:', currentUser?.username || '未登录')
      
      // 构建SSE URL - 修复：移除多余引号，使用正确的URL格式
      const sseUrl = `http://localhost:8000/api/sse/document-status`
      console.log(`🔗 连接SSE端点: ${sseUrl}`)

      // 如果没有SSE服务，创建新的
      if (!this.sseService) {
        console.log('🔧 创建SSE服务:', sseUrl)
        
        this.sseService = initSSE(sseUrl, token)
        
        // 使用正确的消息处理器注册方式
        const handlerId = `background-task-manager-${Date.now()}`
        this.sseHandlerId = handlerId
        this.sseService.addMessageHandler(handlerId, (event: any) => {
          console.log('📨 后台任务管理器收到SSE消息:', event)
          this.handleSSEMessage(event)
        })
        
        console.log(`📝 已注册SSE消息处理器: ${handlerId}`)
      }
      
      // 尝试连接
      console.log('🔄 尝试连接SSE...')
      console.log('🔍 连接参数:', { url: sseUrl, tokenLength: token.length })
      await this.sseService.connect()
      this.isConnected.value = true
      
      console.log('✅ SSE连接成功')
      
    } catch (error) {
      console.error('❌ SSE连接失败:', error)
      this.isConnected.value = false
      
      if (this.sseService) {
        this.sseService.disconnect()
        this.sseService = null
      }
      
      // 重连逻辑
      if (attempt < RECONNECT_CONFIG.maxAttempts) {
        console.log(`🔄 ${RECONNECT_CONFIG.interval}ms后第${attempt + 1}次重连...`)
        setTimeout(() => {
          this.initSSEConnection(attempt + 1)
        }, RECONNECT_CONFIG.interval)
      } else {
        console.error('❌ 达到最大重连次数')
      }
    }
  }

  // 处理SSE消息
  private handleSSEMessage(event: any): void {
    console.log('📊 处理SSE消息:', event)
    console.log('📊 事件类型:', event.type)
    console.log('📊 事件数据:', event.data)
    
    const { type, data } = event
    
    switch (type) {
      case 'document_status_update':
      case 'document_chunking':
      case 'document_vectorizing':
      case 'document_generating_questions':
      case 'document_pending':
      case 'document_processing':
        this.handleDocumentStatusUpdate(data)
        break
      case 'document_completed':
        this.handleDocumentCompleted(data)
        break
      case 'document_failed':
        this.handleDocumentFailed(data)
        break
      default:
        console.log('ℹ️ 未处理的事件类型:', type)
    }
  }

  // 添加任务
  public addTask(
    taskId: string, 
    fileName: string, 
    fileInfo: any, 
    knowledgeId: string, 
    workspaceId: string
  ): void {
    const task: BackgroundTask = {
      id: taskId,
      fileName,
      status: 'pending',
      statusMeta: {},
      createTime: new Date().toISOString(),
      lastUpdate: new Date().toISOString(),
      fileInfo,
      knowledgeId,
      workspaceId
    }
    
    this.tasks.set(taskId, task)
    console.log(`➕ 添加后台任务: ${taskId} (${fileName})`)
    
    // 恢复自动SSE连接，确保能接收状态更新
    if (!this.isConnected.value) {
      console.log('🔌 有新任务需要处理，启动SSE连接')
      this.initSSEConnection()
    } else {
      console.log('📡 SSE已连接，直接使用现有连接')
    }
  }

  // 更新任务状态
  public updateTaskStatus(taskId: string, status: string, statusMeta: any): void {
    const task = this.tasks.get(taskId)
    if (task) {
      task.status = status as any
      task.statusMeta = statusMeta
      task.lastUpdate = new Date().toISOString()
      
      console.log(`🔄 更新任务状态: ${taskId} -> ${status}`)
      
      // 如果任务完成，延时移除
      if (['completed', 'failed', 'cancelled'].includes(status)) {
        setTimeout(() => {
          this.tasks.delete(taskId)
        }, 10000)
      }
    }
  }

  // 处理文档状态更新
  private handleDocumentStatusUpdate(data: any): void {
    console.log('📊 处理状态更新:', data)
    
    // 检查数据是否存在
    if (!data) {
      console.warn('⚠️ 收到空的状态更新数据')
      return
    }
    
    const documentId = data.document_id || data.id
    const status = data.status
    const message = data.message || data.status_message || ''
    const statusMeta = data.status_meta || data.meta || {}
    
    if (documentId && status) {
      this.updateTaskStatus(documentId, status, statusMeta)
      
      // 触发自定义事件 - 统一使用 document_id, status, message 格式
      if (typeof window !== 'undefined') {
        const eventDetail = {
          document_id: documentId,
          status: status,
          message: message
        }
        
        // 根据具体的处理阶段分发不同类型的事件
        const eventType = data.type || 'document_status_update'
        const event = new CustomEvent(eventType, {
          detail: eventDetail
        })
        window.dispatchEvent(event)
        console.log(`📨 已分发事件: ${eventType}`, eventDetail)
        
        // 直接通知Vue组件
        this.notifyVueComponent(eventType, {
          document_id: documentId,
          status: status,
          status_meta: statusMeta,
          message: data.message
        })
      }
    } else {
      console.warn('⚠️ 状态更新数据缺少必要字段:', { documentId, status, data })
    }
  }

  // 处理文档完成
  private handleDocumentCompleted(data: any): void {
    console.log('✅ 处理完成通知:', data)
    
    // 检查数据是否存在
    if (!data) {
      console.warn('⚠️ 收到空的完成通知数据')
      return
    }
    
    const documentId = data.document_id || data.id
    const message = data.message || '文档处理完成'
    const statusMeta = data.status_meta || data.meta || {}
    
    if (documentId) {
      this.updateTaskStatus(documentId, 'completed', statusMeta)
      
      const task = this.tasks.get(documentId)
      const fileName = task?.fileName || data.document_name || data.filename || '未知文档'
      ElMessage.success(`文档 "${fileName}" 处理完成`)
      
      // 触发自定义事件 - 使用统一格式
      if (typeof window !== 'undefined') {
        const event = new CustomEvent('document_completed', {
          detail: {
            document_id: documentId,
            status: 'completed',
            message: message
          }
        })
        window.dispatchEvent(event)
        console.log('📨 已分发事件: document_completed', { document_id: documentId, status: 'completed', message })
        
        // 直接通知Vue组件
        this.notifyVueComponent('document_completed', {
          document_id: documentId,
          status: 'completed',
          status_meta: statusMeta,
          message: message
        })
      }
    } else {
      console.warn('⚠️ 完成通知数据缺少documentId:', data)
    }
  }

  // 处理文档失败
  private handleDocumentFailed(data: any): void {
    console.log('❌ 处理失败通知:', data)
    
    // 检查数据是否存在
    if (!data) {
      console.warn('⚠️ 收到空的失败通知数据')
      return
    }
    
    const documentId = data.document_id || data.id
    const message = data.message || '文档处理失败'
    const statusMeta = data.status_meta || data.meta || {}
    
    if (documentId) {
      this.updateTaskStatus(documentId, 'failed', statusMeta)
      
      const task = this.tasks.get(documentId)
      const fileName = task?.fileName || data.document_name || data.filename || '未知文档'
      const errorMsg = statusMeta.status_message || statusMeta.error || message || '处理失败'
      ElMessage.error(`文档 "${fileName}" 处理失败: ${errorMsg}`)
      
      // 触发自定义事件 - 使用统一格式
      if (typeof window !== 'undefined') {
        const event = new CustomEvent('document_failed', {
          detail: {
            document_id: documentId,
            status: 'failed',
            message: message
          }
        })
        window.dispatchEvent(event)
        console.log('📨 已分发事件: document_failed', { document_id: documentId, status: 'failed', message })
      }
    } else {
      console.warn('⚠️ 失败通知数据缺少documentId:', data)
    }
  }

  // 获取任务状态统计
  public getTaskStatus(): TaskStatus {
    const taskArray = Array.from(this.tasks.values())
    return {
      total: taskArray.length,
      pending: taskArray.filter(t => t.status === 'pending').length,
      processing: taskArray.filter(t => t.status === 'processing').length,
      completed: taskArray.filter(t => t.status === 'completed').length,
      failed: taskArray.filter(t => t.status === 'failed').length,
      tasks: taskArray
    }
  }

  // 获取特定知识库的任务
  public getTasksByKnowledge(knowledgeId: string): BackgroundTask[] {
    return Array.from(this.tasks.values()).filter(task => task.knowledgeId === knowledgeId)
  }

  // 获取特定工作区的任务
  public getTasksByWorkspace(workspaceId: string): BackgroundTask[] {
    return Array.from(this.tasks.values()).filter(task => task.workspaceId === workspaceId)
  }

  // 断开SSE连接
  public disconnect(): void {
    if (this.sseService && this.sseHandlerId) {
      // 移除消息处理器
      this.sseService.removeMessageHandler(this.sseHandlerId)
      console.log(`🗑️ 已移除SSE消息处理器: ${this.sseHandlerId}`)
      this.sseHandlerId = null
    }
    
    if (this.sseService) {
      this.sseService.disconnect()
      this.sseService = null
    }
    this.isConnected.value = false
    console.log('🔌 SSE连接已断开')
  }

  // 销毁管理器
  public destroy(): void {
    this.disconnect()
    this.tasks.clear()
    console.log('🗑️ 后台任务管理器已销毁')
  }
  
  // 清理完成的任务
  public cleanupCompletedTasks(): void {
    console.log('🧹 开始清理已完成的任务...')
    let cleanedCount = 0
    
    // 遍历所有任务，清理已完成的任务
    this.tasks.forEach((task, taskId) => {
      if (['completed', 'failed', 'cancelled'].includes(task.status)) {
        this.tasks.delete(taskId)
        cleanedCount++
      }
    })
    
    console.log(`✅ 已清理 ${cleanedCount} 个已完成的任务`)
  }
  
  // 获取任务统计信息（用于调试）
  public getTaskStats(): any {
    const taskArray = Array.from(this.tasks.values())
    return {
      total: taskArray.length,
      pending: taskArray.filter(t => t.status === 'pending').length,
      processing: taskArray.filter(t => t.status === 'processing').length,
      completed: taskArray.filter(t => t.status === 'completed').length,
      failed: taskArray.filter(t => t.status === 'failed').length,
      cancelled: taskArray.filter(t => t.status === 'cancelled').length,
      chunking: taskArray.filter(t => t.status === 'chunking').length,
      queued: taskArray.filter(t => t.status === 'queued').length
    }
  }

  // 强制连接SSE
  public async forceConnectSSE(): Promise<void> {
    console.log('🔧 强制连接SSE - 忽略当前状态')
    // 重置连接状态，强制重新连接
    this.isConnected.value = false
    if (this.sseService) {
      console.log('🔄 断开现有SSE服务')
      if (this.sseHandlerId) {
        this.sseService.removeMessageHandler(this.sseHandlerId)
        this.sseHandlerId = null
      }
      this.sseService.disconnect()
      this.sseService = null
    }
    await this.initSSEConnection()
  }

  // 获取连接诊断信息
  public getSSEConnectionDiagnostics(): any {
    if (!this.sseService) {
      return { status: 'NO_SERVICE', message: 'SSE服务未初始化' }
    }
    
    return {
      status: this.sseService.getConnectionState(),
      isConnected: this.sseService.isConnected(),
      url: this.sseService.url || 'unknown',
      connectionTime: this.isConnected.value ? '已连接' : '未连接'
    }
  }

  // 手动测试SSE连接（用于调试）
  public async testSSEConnection(): Promise<any> {
    console.log('🔍 手动测试SSE连接...')
    
    const token = localStorage.getItem('token')
    if (!token) {
      return { success: false, error: '未找到token' }
    }
    
    try {
      // 测试HTTP请求到SSE端点
      const testUrl = 'http://localhost:8000/api/sse/document-status'
      const response = await fetch(testUrl, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Accept': 'text/event-stream',
          'Cache-Control': 'no-cache'
        }
      })
      
      console.log('🔍 HTTP响应状态:', response.status)
      console.log('🔍 HTTP响应头:', Object.fromEntries(response.headers.entries()))
      
      if (!response.ok) {
        const errorText = await response.text()
        console.error('❌ HTTP错误:', errorText)
        return { 
          success: false, 
          error: `HTTP ${response.status}: ${errorText}` 
        }
      }
      
      return { 
        success: true, 
        message: '手动HTTP测试成功',
        status: response.status,
        headers: Object.fromEntries(response.headers.entries())
      }
      
    } catch (error: any) {
      console.error('❌ 手动测试失败:', error)
      return { 
        success: false, 
        error: error.message || '网络错误' 
      }
    }
  }
}

// 导出单例实例
export const backgroundTaskManager = BackgroundTaskManager.getInstance()

// 挂载到全局
if (typeof window !== 'undefined') {
  (window as any).backgroundTaskManager = backgroundTaskManager
  console.log('🔧 后台任务管理器已挂载到 window.backgroundTaskManager')
  
  // 添加调试快捷方式
  ;(window as any).testSSE = async () => {
    console.log('🔍 快速SSE测试...')
    const result = await backgroundTaskManager.testSSEConnection()
    console.log('🔍 测试结果:', result)
    return result
  }
  
  console.log('💡 调试提示: 可在控制台运行 testSSE() 来测试SSE连接')
}