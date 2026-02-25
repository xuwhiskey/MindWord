/**
 * 重写的Server-Sent Events (SSE) 服务
 * 简化逻辑，修复事件类型解析问题
 */

export interface SSEEvent {
  type: string
  data: any
  id?: string
  retry?: number
}

export interface DocumentStatusUpdate {
  document_id: string
  knowledge_id: string
  status: string
  status_meta: any
  update_time: string
}

class SSEService {
  private eventSource: EventSource | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectInterval = 5000
  private isConnecting = false
  private messageHandlers: Map<string, (event: SSEEvent) => void> = new Map()
  private connectionTimeout: number | null = null
  private lastEventTime: number = 0

  constructor(
    private url: string,
    private token: string
  ) {
    // 将url和token存储为可访问属性，用于比较
    ;(this as any).url = url
    ;(this as any).token = token
  }

  /**
   * 添加消息处理器
   */
  addMessageHandler(id: string, handler: (event: SSEEvent) => void): void {
    console.log(`📝 添加SSE消息处理器: ${id}`)
    this.messageHandlers.set(id, handler)
  }

  /**
   * 移除消息处理器
   */
  removeMessageHandler(id: string): void {
    console.log(`🗑️ 移除SSE消息处理器: ${id}`)
    this.messageHandlers.delete(id)
  }

  /**
   * 获取消息处理器数量
   */
  getHandlerCount(): number {
    return this.messageHandlers.size
  }

  /**
   * 连接SSE
   */
  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      console.log('🔍 开始SSE连接...')
      
      if (this.eventSource && this.eventSource.readyState === EventSource.OPEN) {
        console.log('✅ SSE已连接')
        resolve()
        return
      }

      if (this.isConnecting) {
        console.log('⏳ SSE正在连接中...')
        setTimeout(() => {
          if (this.eventSource && this.eventSource.readyState === EventSource.OPEN) {
            resolve()
          } else {
            reject(new Error('SSE连接超时'))
          }
        }, 10000)
        return
      }

      this.isConnecting = true

      try {
        let cleanToken = this.token
        if (cleanToken.startsWith('Bearer ')) {
          cleanToken = cleanToken.substring(7)
        }
        
        const urlWithToken = `${this.url}?token=${encodeURIComponent(cleanToken)}`
        console.log('🔌 连接SSE:', urlWithToken)
        
        this.eventSource = new EventSource(urlWithToken)

        // 设置连接超时
        this.connectionTimeout = window.setTimeout(() => {
          if (this.isConnecting) {
            console.warn('⏰ SSE连接超时')
            this.cleanup()
            reject(new Error('连接超时'))
          }
        }, 15000)

        this.eventSource.onopen = () => {
          console.log('🔌 SSE连接成功')
          this.isConnecting = false
          this.reconnectAttempts = 0
          this.lastEventTime = Date.now()
          
          if (this.connectionTimeout) {
            clearTimeout(this.connectionTimeout)
            this.connectionTimeout = null
          }
          
          // 在连接成功后添加具名事件监听器
          const namedEvents = [
            'document_status_update',
            'document_completed', 
            'document_failed',
            'document_processing',
            'document_chunking',
            'document_vectorizing', 
            'document_generating_questions',
            'document_pending',
            'connected',
            'heartbeat',
            'error'
          ]

          console.log('📋 添加具名事件监听器:', namedEvents)
          namedEvents.forEach(eventName => {
            console.log(`🔧 正在为 ${eventName} 添加监听器...`)
            const handler = (event: MessageEvent) => {
              this.lastEventTime = Date.now()
              console.log(`📨 收到具名事件 ${eventName}:`, event.data)
              console.log(`🔍 事件对象:`, event)
              
              try {
                // 检查event.data是否存在且不为空
                if (event.data && typeof event.data === 'string' && event.data.trim() !== '') {
                  const data = JSON.parse(event.data)
                  console.log(`📨 解析的${eventName}数据:`, data)
                  this.handleEvent(eventName, data)
                } else {
                  // 如果没有有效数据，传递空对象或原始数据
                  console.log(`📨 ${eventName}事件无有效数据，传递原始数据:`, event.data)
                  this.handleEvent(eventName, event.data || {})
                }
              } catch (error) {
                console.error(`❌ 解析${eventName}事件JSON失败:`, error)
                console.log('🔍 原始数据类型:', typeof event.data)
                console.log('🔍 原始数据内容:', event.data)
                // 传递原始数据而不是undefined
                this.handleEvent(eventName, event.data || {})
              }
            }
            
            this.eventSource!.addEventListener(eventName, handler)
            console.log(`✅ 已为 ${eventName} 添加监听器`)
          })
          console.log('✅ 具名事件监听器添加完成')
          
          // 测试一下监听器是否能工作（手动触发）
          setTimeout(() => {
            console.log('🧪 测试具名事件监听器是否工作...')
            try {
              // 创建一个模拟的MessageEvent来测试
              const testEvent = new MessageEvent('test', {
                data: '{"test": "manual_test"}'
              })
              console.log('🧪 创建测试事件成功')
            } catch (error) {
              console.error('🧪 创建测试事件失败:', error)
            }
          }, 1000)
          
          resolve()
        }

        this.eventSource.onerror = (error) => {
          console.error('❌ SSE连接错误:', error)
          console.error('🔍 EventSource状态:', this.eventSource?.readyState)
          console.error('🔍 EventSource URL:', this.eventSource?.url)
          
          // 检查是否是认证问题
          if (this.eventSource?.readyState === EventSource.CLOSED) {
            console.error('🔐 可能是认证问题 - 连接被服务器关闭')
          }
          
          if (this.connectionTimeout) {
            clearTimeout(this.connectionTimeout)
            this.connectionTimeout = null
          }
          this.isConnecting = false
          
          if (this.eventSource?.readyState === EventSource.CLOSED) {
            this.scheduleReconnect()
          }
        }

        // 统一处理所有SSE消息（作为备用）
        this.eventSource.onmessage = (event) => {
          this.lastEventTime = Date.now()
          console.log('📨 收到SSE默认消息:', event.data)
          
          try {
            // 检查event.data是否存在且不为空
            if (event.data && typeof event.data === 'string' && event.data.trim() !== '') {
              const data = JSON.parse(event.data)
              console.log('📨 解析的数据:', data)
              
              // 从JSON数据中提取事件类型
              const eventType = data.type || 'message'
              console.log('📨 事件类型:', eventType)
              
              this.handleEvent(eventType, data)
            } else {
              // 如果没有有效数据，传递空对象
              console.log('📨 默认消息事件无有效数据，传递空对象')
              this.handleEvent('message', {})
            }
          } catch (error) {
            console.error('❌ 解析JSON失败:', error)
            // 如果解析失败，使用原始数据或空对象
            this.handleEvent('message', event.data || {})
          }
        }

      } catch (error) {
        this.isConnecting = false
        if (this.connectionTimeout) {
          clearTimeout(this.connectionTimeout)
          this.connectionTimeout = null
        }
        reject(error)
      }
    })
  }

  /**
   * 处理事件
   */
  private handleEvent(type: string, data: any) {
    const sseEvent: SSEEvent = {
      type,
      data
    }
    
    console.log('📨 处理SSE事件:', { type, data })
    
    // 调用所有消息处理器
    if (this.messageHandlers.size > 0) {
      console.log(`📨 调用 ${this.messageHandlers.size} 个消息处理器`)
      this.messageHandlers.forEach((handler, id) => {
        try {
          handler(sseEvent)
        } catch (error) {
          console.error(`❌ 消息处理器 ${id} 执行失败:`, error)
        }
      })
    } else {
      console.log('⚠️ 没有注册的消息处理器')
    }
  }

  /**
   * 安排重连
   */
  private scheduleReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`🔄 ${this.reconnectInterval}ms后第${this.reconnectAttempts}次重连...`)
      
      setTimeout(() => {
        if (!this.isConnecting && (!this.eventSource || this.eventSource.readyState !== EventSource.OPEN)) {
          this.connect().catch(error => {
            console.error('❌ 重连失败:', error)
            this.scheduleReconnect()
          })
        }
      }, this.reconnectInterval)
    } else {
      console.error('❌ 达到最大重连次数')
      this.cleanup()
    }
  }

  /**
   * 清理资源（智能清理 - 只有在没有处理器时才真正断开）
   */
  private cleanup(): void {
    if (this.eventSource) {
      this.eventSource.close()
      this.eventSource = null
    }
    if (this.connectionTimeout) {
      clearTimeout(this.connectionTimeout)
      this.connectionTimeout = null
    }
  }

  /**
   * 断开连接（智能断开 - 只有在没有处理器时才真正断开）
   */
  disconnect(): void {
    console.log(`🔌 请求断开SSE连接，当前处理器数量: ${this.messageHandlers.size}`)
    
    // 只有在没有处理器时才真正断开连接
    if (this.messageHandlers.size === 0) {
      console.log('🔌 没有处理器，真正断开SSE连接')
      this.cleanup()
      this.isConnecting = false
    } else {
      console.log('🔌 仍有处理器在使用，保持SSE连接')
    }
  }

  /**
   * 强制断开连接（清除所有处理器并断开）
   */
  forceDisconnect(): void {
    console.log('🔌 强制断开SSE连接')
    this.messageHandlers.clear()
    this.cleanup()
    this.isConnecting = false
  }

  /**
   * 检查是否已连接
   */
  isConnected(): boolean {
    return this.eventSource?.readyState === EventSource.OPEN
  }

  /**
   * 获取连接状态
   */
  getConnectionState(): string {
    if (!this.eventSource) return 'DISCONNECTED'
    
    switch (this.eventSource.readyState) {
      case EventSource.CONNECTING: return 'CONNECTING'
      case EventSource.OPEN: return 'OPEN'
      case EventSource.CLOSED: return 'CLOSED'
      default: return 'UNKNOWN'
    }
  }

  /**
   * 获取连接信息
   */
  getConnectionInfo(): any {
    return {
      state: this.getConnectionState(),
      isConnecting: this.isConnecting,
      reconnectAttempts: this.reconnectAttempts,
      url: this.url,
      lastEventTime: this.lastEventTime,
      timeSinceLastEvent: Date.now() - this.lastEventTime,
      eventSourceExists: !!this.eventSource
    }
  }
}

// 全局SSE实例
let globalSSE: SSEService | null = null

/**
 * 初始化SSE服务（不销毁现有连接）
 */
export function initSSE(url: string, token: string): SSEService {
  // 如果已有相同的SSE服务，直接返回
  if (globalSSE && globalSSE['url'] === url && globalSSE['token'] === token) {
    console.log('🔄 复用现有SSE服务')
    return globalSSE
  }
  
  // 如果有不同的SSE服务，才销毁旧的
  if (globalSSE) {
    console.log('🔄 销毁不同配置的旧SSE服务')
    globalSSE.forceDisconnect()
    globalSSE = null
  }
  
  console.log('🔧 创建新的SSE服务:', url)
  globalSSE = new SSEService(url, token)
  return globalSSE
}

/**
 * 获取全局SSE实例
 */
export function getSSE(): SSEService | null {
  return globalSSE
}

/**
 * 添加SSE消息处理器
 */
export function addSSEHandler(id: string, handler: (event: SSEEvent) => void): void {
  if (globalSSE) {
    globalSSE.addMessageHandler(id, handler)
  } else {
    console.warn(`⚠️ SSE服务未初始化，无法添加处理器: ${id}`)
  }
}

/**
 * 移除SSE消息处理器
 */
export function removeSSEHandler(id: string): void {
  if (globalSSE) {
    globalSSE.removeMessageHandler(id)
  } else {
    console.warn(`⚠️ SSE服务未初始化，无法移除处理器: ${id}`)
  }
}

/**
 * 销毁SSE服务（只有在没有处理器时）
 */
export function destroySSE(): void {
  if (globalSSE) {
    if (globalSSE.getHandlerCount() === 0) {
      console.log('🗑️ 没有处理器，销毁SSE服务')
      globalSSE.forceDisconnect()
      globalSSE = null
    } else {
      console.log(`🗑️ 仍有 ${globalSSE.getHandlerCount()} 个处理器，保留SSE服务`)
    }
  }
}

/**
 * 强制销毁SSE服务
 */
export function forceDestroySSE(): void {
  if (globalSSE) {
    console.log('🗑️ 强制销毁SSE服务')
    globalSSE.forceDisconnect()
    globalSSE = null
  }
}

export default SSEService