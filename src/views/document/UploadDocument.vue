<template>
  <div class="upload-document p-12-24">
          <div class="flex align-center mb-16">
        <el-button @click="goBack" type="text" style="margin-left: -4px">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <h3 style="display: inline-block">上传文档</h3>
        
        <!-- 清理失败文档按钮 -->
        <el-button 
          type="warning" 
          size="small" 
          @click="cleanupFailedDocuments"
          :loading="cleanupLoading"
          class="ml-8"
        >
          <el-icon><Delete /></el-icon>
          清理失败文档
        </el-button>
        
        <!-- 诊断数据库按钮 -->
        <el-button 
          type="info" 
          size="small" 
          @click="diagnoseDatabase"
          :loading="diagnoseLoading"
        >
          <el-icon><Search /></el-icon>
          诊断数据库
        </el-button>
      </div>
    <el-card style="--el-card-padding: 0">
      <div class="upload-document__main flex" v-loading="loading">
        <div class="upload-document__component main-calc-height">
          <el-scrollbar>
            <template v-if="active === 0">
              <div class="upload-component p-24">
                <!-- 上传文档 -->
                <UploadComponent 
                  ref="UploadComponentRef" 
                  @files-changed="handleFilesChanged"
                />
                <!-- 第一步的按钮 -->
                <div class="footer-actions mt-24 text-right">
                  <el-button @click="goBack" :disabled="loading">
                    取消
                  </el-button>
                  <el-button @click="next" type="primary" :disabled="loading">
                    下一步
                  </el-button>
                </div>
              </div>
            </template>
            <template v-else-if="active === 1">
              <SetRules 
                ref="SetRulesRef" 
                :files="documentsFiles"
                @go-back="goBack"
                @prev="prev"
                @submit="submit"
                @complete="handleComplete"
              />
            </template>
            <template v-else-if="active === 2">
              <ResultSuccess :data="successInfo" />
            </template>
          </el-scrollbar>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onUnmounted, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'
import SetRules from './upload/SetRules.vue'
import ResultSuccess from './upload/ResultSuccess.vue'
import UploadComponent from './upload/UploadComponent.vue'
import { backgroundTaskManager } from '@/utils/background-task-manager'
import useStore from '@/stores'

const router = useRouter()
const route = useRoute()
const { user } = useStore()

const {
  params: { folderId },
  query: { id }, // id为knowledgeID，有id的是上传文档
} = route

// 工作区一律以当前用户选中的工作区为准，避免 default 与实际 workspace 不一致
const workspaceId = computed(() => user.getWorkspaceId() || 'default')

const SetRulesRef = ref()
const UploadComponentRef = ref()

const loading = ref(false)
const disabled = ref(false)
const active = ref(0)
const successInfo = ref<any>(null)
const cleanupLoading = ref(false)
const diagnoseLoading = ref(false)

// 文件数据
const documentsFiles = ref<UploadFile[]>([])

// 使用全局后台任务管理器
const taskManager = backgroundTaskManager

// 处理文件列表变化
const handleFilesChanged = (files: UploadFile[]) => {
  documentsFiles.value = files
}

// 不再需要轮询，完全依赖SSE

// 初始化SSE连接
const initSSEConnection = async () => {
  try {
    await taskManager.initSSEConnection()
  } catch (error) {
    console.error('❌ SSE连接失败:', error)
  }
}

// 这些函数现在由全局任务管理器处理，不再需要本地实现

// 获取文件类型
const getFileType = (filename: string) => {
  const extension = filename.split('.').pop()?.toLowerCase()
  const typeMap: { [key: string]: string } = {
    'pdf': 'PDF',
    'docx': 'Word',
    'doc': 'Word',
    'xlsx': 'Excel',
    'xls': 'Excel',
    'txt': 'Text',
    'md': 'Markdown'
  }
  return typeMap[extension || ''] || 'Unknown'
}

// 清理失败文档
const cleanupFailedDocuments = async () => {
  try {
    cleanupLoading.value = true
    console.log('🧹 开始清理失败文档...')
    
    const response = await fetch(`/admin/api/workspace/${workspaceId}/knowledge/${id}/document/cleanup`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    })
    
    if (!response.ok) {
      const errorText = await response.text()
      throw new Error(`HTTP ${response.status}: ${response.statusText} - ${errorText}`)
    }
    
    const result = await response.json()
    console.log('✅ 清理失败文档成功:', result)
    
    ElMessage.success(result.data.message || '清理失败文档成功')
    
  } catch (error) {
    console.error('❌ 清理失败文档失败:', error)
    const errorMessage = error instanceof Error ? error.message : '未知错误'
    ElMessage.error(`清理失败文档失败: ${errorMessage}`)
  } finally {
    cleanupLoading.value = false
  }
}

// 诊断数据库
const diagnoseDatabase = async () => {
  try {
    diagnoseLoading.value = true
    console.log('🔍 开始诊断数据库...')
    
    const response = await fetch(`/admin/api/workspace/${workspaceId}/knowledge/${id}/document/diagnose`, {
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('token')}`
      }
    })
    
    if (!response.ok) {
      const errorText = await response.text()
      throw new Error(`HTTP ${response.status}: ${response.statusText} - ${errorText}`)
    }
    
    const result = await response.json()
    console.log('✅ 数据库诊断成功:', result)
    
    // 显示诊断结果
    const diagnosis = result.data
    let message = `数据库诊断完成\n`
    message += `知识库: ${diagnosis.knowledge_name}\n`
    message += `总文档数: ${diagnosis.total_documents}\n`
    message += `状态分布: ${JSON.stringify(diagnosis.status_distribution)}\n`
    
    if (diagnosis.duplicate_names.length > 0) {
      message += `重复名称: ${diagnosis.duplicate_names.join(', ')}\n`
    }
    
    if (diagnosis.has_issues) {
      ElMessage.warning(message)
    } else {
      ElMessage.success(message)
    }
    
  } catch (error) {
    console.error('❌ 数据库诊断失败:', error)
    const errorMessage = error instanceof Error ? error.message : '未知错误'
    ElMessage.error(`数据库诊断失败: ${errorMessage}`)
  } finally {
    diagnoseLoading.value = false
  }
}

// 处理任务完成事件
const handleTaskCompleted = (event: CustomEvent) => {
  console.log(`🎉 收到任务完成事件:`, event.detail)
  
  // 检查事件数据是否存在
  if (!event.detail) {
    console.warn('⚠️ 收到空的任务完成事件')
    return
  }
  
  const { documentId, fileName, statusMeta } = event.detail
  
  // 检查必要字段
  if (!fileName) {
    console.warn('⚠️ 任务完成事件缺少fileName:', event.detail)
    return
  }
  
  console.log(`🎉 收到任务完成事件: ${documentId} - ${fileName}`)
  
  // 更新文件状态
  if (SetRulesRef.value) {
    SetRulesRef.value.updateFileStatus(fileName, 'completed', 100, '处理完成')
  }
}

// 处理任务失败事件
const handleTaskFailed = (event: CustomEvent) => {
  console.log(`💥 收到任务失败事件:`, event.detail)
  
  // 检查事件数据是否存在
  if (!event.detail) {
    console.warn('⚠️ 收到空的任务失败事件')
    return
  }
  
  const { documentId, fileName, statusMeta } = event.detail
  
  // 检查必要字段
  if (!fileName) {
    console.warn('⚠️ 任务失败事件缺少fileName:', event.detail)
    return
  }
  
  console.log(`💥 收到任务失败事件: ${documentId} - ${fileName}`)
  
  // 更新文件状态
  if (SetRulesRef.value) {
    const errorMsg = statusMeta?.status_message || statusMeta?.error || statusMeta?.message || '处理失败'
    SetRulesRef.value.updateFileStatus(fileName, 'failed', 0, errorMsg)
  }
}

// 返回函数
const goBack = () => {
  // 返回到知识库文档列表页面
  router.push({
    path: `/knowledge/${id}/${folderId}/document`
  })
}

// 处理完成按钮点击
const handleComplete = async () => {
  // 检查是否还有正在处理的任务
  const taskStatus = taskManager.getTaskStatus()
  
      if (taskStatus.total > 0) {
      // 显示后台处理提示
      ElMessage.success(`文档处理将在后台继续进行，当前还有 ${taskStatus.total} 个文档在处理中`)
      
      // 确保SSE连接保持活跃
      await initSSEConnection()
      
      // 跳转到文档列表页面
      router.push({
        path: `/knowledge/${id}/${folderId}/document`
      })
    } else {
      // 没有后台任务，直接跳转
      router.push({
        path: `/knowledge/${id}/${folderId}/document`
      })
    }
}

async function next() {
  disabled.value = true
  if (await UploadComponentRef.value.validate()) {
    active.value = 1
  }
  disabled.value = false
}

async function prev() {
  active.value = 0
}

async function submit() {
  loading.value = true
  // 声明变量到外层作用域，以便在catch块中使用
  let finalUploadedCount = 0
  
  try {
    if (!documentsFiles.value.length) {
      ElMessage.error('请先上传文件')
      loading.value = false
      return
    }
    
    const rules = SetRulesRef.value.getRules()
    
    // 显示上传成功消息
    ElMessage.success('文件上传成功，正在后台处理中...')
    
    // 异步处理所有文件
    const processPromises = documentsFiles.value.map(async (file, index) => {
      try {
        // 更新文件状态为处理中
        SetRulesRef.value.updateFileStatus(file.name, 'processing', 0, '开始处理...')
        
        const formData = new FormData()
        if (file.raw) {
          formData.append('file', file.raw)
        } else {
          console.warn(`文件 ${file.name} 没有原始数据，跳过上传`)
          SetRulesRef.value.updateFileStatus(file.name, 'failed', 0, '文件数据缺失')
          return
        }
        
        formData.append('chunk_size', rules.chunkSize.toString())
        formData.append('chunk_overlap', rules.chunkOverlap.toString())
        formData.append('generate_questions', rules.generateQuestions.toString())
        formData.append('vectorize', rules.vectorize.toString())
        
        // 调用API上传文档
        console.log(`🚀 开始上传文档: ${file.name}`)
        console.log(`📊 上传参数:`, {
          workspaceId: workspaceId.value,
          knowledgeId: id,
          chunkSize: rules.chunkSize,
          chunkOverlap: rules.chunkOverlap,
          generateQuestions: rules.generateQuestions,
          vectorize: rules.vectorize
        })
        
        const uploadUrl = `/admin/api/workspace/${workspaceId.value}/knowledge/${id}/document/upload`
        console.log(`🌐 上传URL: ${uploadUrl}`)
        
        const response = await fetch(uploadUrl, {
          method: 'POST',
          body: formData,
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        })
        
        console.log(`📡 上传响应状态: ${response.status} ${response.statusText}`)
        
        if (!response.ok) {
          const errorText = await response.text()
          console.error(`❌ 上传失败响应内容:`, errorText)
          throw new Error(`HTTP ${response.status}: ${response.statusText} - ${errorText}`)
        }
        
        const result = await response.json()
        console.log('✅ 文档上传成功，响应结果:', result)
        
        if (result.data && result.data.document_id) {
          // 添加到后台任务管理
          taskManager.addTask(
            result.data.document_id, 
            file.name, 
            {
              size: file.size,
              type: getFileType(file.name),
              rules: rules
            },
            id as string,
            workspaceId.value as string
          )
          
          // 更新文件状态为已上传，等待SSE通知
          SetRulesRef.value.updateFileStatus(file.name, 'uploaded', 100, '已上传，等待处理...')
        } else {
          SetRulesRef.value.updateFileStatus(file.name, 'failed', 0, '上传响应异常')
        }
        
      } catch (uploadError) {
        console.error('单个文件上传失败:', uploadError)
        const errorMessage = uploadError instanceof Error ? uploadError.message : '未知错误'
        SetRulesRef.value.updateFileStatus(file.name, 'failed', 0, `处理失败: ${errorMessage}`)
        ElMessage.error(`文件 ${file.name} 上传失败: ${errorMessage}`)
      }
    })
    
    // 等待所有文件上传完成（不等待处理完成）
    await Promise.allSettled(processPromises)
    
    // 检查本次上传成功的文件数量
    const uploadedFiles = documentsFiles.value.filter(file => {
      const fileStatus = SetRulesRef.value.getFileStatus ? SetRulesRef.value.getFileStatus(file.name) : null;
      return fileStatus && fileStatus.status === 'uploaded';
    })
    
    const uploadedCount = uploadedFiles.length
    
    // 声明变量到外层作用域，以便在catch块中使用
    let finalUploadedCount = uploadedCount
    
    if (uploadedCount > 0) {
      // 有文件成功上传，立即显示成功并跳转
      ElMessage.success(`成功上传 ${uploadedCount} 个文档`)
      
      // 清理上传文件列表
      documentsFiles.value = []
      
      // 立即跳转到文档列表页面
      router.push(`/knowledge/${id}/default/document`)
      
    } else {
      // 没有文件上传成功
      ElMessage.error('所有文档上传失败')
    }
    
  } catch (error) {
    console.error('上传文档失败:', error)
    // 只有在没有文件成功上传时才显示错误消息
    if (finalUploadedCount === 0) {
      ElMessage.error('上传文档失败')
    }
  } finally {
    loading.value = false
  }
}

// 清理上传缓存
const cleanupUploadCache = () => {
  console.log('🧹 清理上传缓存...')
  
  // 清理文件列表
  documentsFiles.value = []
  
  // 通知子组件清理状态
  if (SetRulesRef.value && typeof SetRulesRef.value.clearAll === 'function') {
    SetRulesRef.value.clearAll()
  }
  
  // 清理任务管理器中的临时任务
  if (taskManager) {
    const taskStatus = taskManager.getTaskStatus()
    console.log(`📊 当前任务状态:`, taskStatus)
  }
  
  console.log('✅ 上传缓存清理完成')
}

// 组件挂载时初始化SSE
onMounted(async () => {
  await initSSEConnection()
  
  // 监听任务完成和失败事件
  window.addEventListener('taskCompleted', handleTaskCompleted as EventListener)
  window.addEventListener('taskFailed', handleTaskFailed as EventListener)
})

// 组件卸载时的清理
onUnmounted(() => {
  // 移除事件监听器
  window.removeEventListener('taskCompleted', handleTaskCompleted as EventListener)
  window.removeEventListener('taskFailed', handleTaskFailed as EventListener)
  
  // 清理上传缓存
  cleanupUploadCache()
  
  // 注意：SSE连接由全局任务管理器维护，不会因为组件卸载而断开
})
</script>

<style lang="scss" scoped>
.upload-document {
  .main-calc-height {
    min-height: calc(100vh - 200px);
  }
  
  .upload-document__main {
    .upload-document__component {
      flex: 1;
    }
  }
  
  .footer-actions {
    border-top: 1px solid #e4e7ed;
    padding-top: 16px;
    
    .el-button {
      margin-left: 12px;
      
      &:first-child {
        margin-left: 0;
      }
    }
  }
}
</style>
