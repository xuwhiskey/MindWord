<template>
  <div class="gemini-result-container">
    <div class="result-card">
      <div class="success-header">
        <div class="icon-halo">
          <el-icon class="success-icon" color="#34a853" :size="48">
            <CircleCheckFilled />
          </el-icon>
        </div>
        
        <h2 class="success-title">{{ data?.message || '文档上传成功' }}</h2>
        
        <p class="success-desc">
          AI 正在对文档进行深度解析与向量化处理。
        </p>
      </div>

      <div class="file-summary-section" v-if="data?.documents?.length">
        <div class="section-title">本次上传</div>
        <div class="file-pill-list">
          <div v-for="(doc, index) in data.documents" :key="index" class="file-pill">
            <el-icon><Document /></el-icon>
            <span class="fname">{{ doc.name }}</span>
            <span class="fsize">{{ formatFileSize(doc.size) }}</span>
          </div>
        </div>
      </div>
      
      <div class="background-tasks-section" v-if="realtimeTaskStatus.total">
        <div class="section-header">
          <span class="label">实时处理进度</span>
          <span class="value-badge">Total: {{ realtimeTaskStatus.total }}</span>
        </div>

        <div class="status-grid">
          <div class="status-bubble pending">
            <div class="bubble-val">{{ realtimeTaskStatus.pending }}</div>
            <div class="bubble-label">等待中</div>
          </div>
          <div class="status-bubble processing">
            <div class="bubble-val">{{ realtimeTaskStatus.processing }}</div>
            <div class="bubble-label">处理中</div>
            <div class="pulse-ring"></div>
          </div>
          <div class="status-bubble completed">
            <div class="bubble-val">{{ realtimeTaskStatus.completed }}</div>
            <div class="bubble-label">已完成</div>
          </div>
          <div class="status-bubble failed" v-if="realtimeTaskStatus.failed > 0">
            <div class="bubble-val">{{ realtimeTaskStatus.failed }}</div>
            <div class="bubble-label">失败</div>
          </div>
        </div>
        
        <div class="gemini-tip-box mt-24">
          <el-icon class="tip-icon"><InfoFilled /></el-icon>
          <div class="tip-content">
            <p class="tip-title">后台自动处理中</p>
            <p class="tip-text">您可以离开当前页面，系统会通过 SSE 推送实时进度。处理完成后即可在知识库中检索。</p>
          </div>
        </div>
      </div>
      
      <div class="action-footer">
        <el-button class="btn-secondary" @click="goBack">返回列表</el-button>
        <el-button type="primary" class="btn-primary" @click="uploadMore">继续上传</el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { CircleCheckFilled, Document, InfoFilled } from '@element-plus/icons-vue'
import { useRouter, useRoute } from 'vue-router'
import { ref, onMounted, onUnmounted } from 'vue'
import { backgroundTaskManager } from '@/utils/background-task-manager'

interface Props {
  data?: {
    message?: string
    documents?: Array<{
      name: string
      size: number
    }>
    backgroundTasks?: {
      total: number
      pending: number
      processing: number
      completed: number
      failed: number
      tasks: Array<any>
    }
  }
}

const props = defineProps<Props>()
const router = useRouter()
const route = useRoute()

// 实时任务状态
const realtimeTaskStatus = ref(props.data?.backgroundTasks || {
  total: 0,
  pending: 0,
  processing: 0,
  completed: 0,
  failed: 0
})

// 更新任务状态
const updateTaskStatus = () => {
  const status = backgroundTaskManager.getTaskStatus()
  realtimeTaskStatus.value = status
}

const handleTaskStatusUpdate = () => updateTaskStatus()
const handleTaskCompleted = () => updateTaskStatus()
const handleTaskFailed = () => updateTaskStatus()

onMounted(() => {
  updateTaskStatus()
  window.addEventListener('taskStatusUpdate', handleTaskStatusUpdate as EventListener, false)
  window.addEventListener('taskCompleted', handleTaskCompleted as EventListener, false)
  window.addEventListener('taskFailed', handleTaskFailed as EventListener, false)
  const interval = setInterval(updateTaskStatus, 2000)
  ;(window as any).__taskStatusInterval = interval
})

onUnmounted(() => {
  window.removeEventListener('taskStatusUpdate', handleTaskStatusUpdate as EventListener)
  window.removeEventListener('taskCompleted', handleTaskCompleted as EventListener)
  window.removeEventListener('taskFailed', handleTaskFailed as EventListener)
  if ((window as any).__taskStatusInterval) {
    clearInterval((window as any).__taskStatusInterval)
  }
})

const formatFileSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const goBack = () => {
  const { folderId } = route.params
  const { id } = route.query
  router.push({ path: `/knowledge/${id}/${folderId}/document` })
}

const uploadMore = () => {
  router.go(-1)
}
</script>

<style lang="scss" scoped>
$bg-color: #f8fafd;
$card-bg: #ffffff;
$primary-color: #1a73e8;
$success-color: #34a853;
$text-main: #202124;
$text-sec: #5f6368;

.gemini-result-container {
  display: flex;
  justify-content: center;
  padding: 40px 20px;
  background-color: transparent;

  .result-card {
    width: 100%;
    max-width: 640px;
    background: $card-bg;
    border-radius: 24px;
    padding: 40px;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.04);
    text-align: center;
  }
}

.success-header {
  margin-bottom: 32px;
  
  .icon-halo {
    width: 80px;
    height: 80px;
    margin: 0 auto 16px;
    border-radius: 50%;
    background: #e6f4ea; /* 极浅的绿色 */
    display: flex;
    align-items: center;
    justify-content: center;
    animation: scale-in 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275);
    
    .success-icon {
      animation: check-pop 0.6s 0.2s cubic-bezier(0.175, 0.885, 0.32, 1.275) both;
    }
  }

  .success-title {
    font-size: 24px;
    font-weight: 500; /* Google Sans Medium */
    color: $text-main;
    margin-bottom: 8px;
    font-family: 'Google Sans', sans-serif;
  }

  .success-desc {
    color: $text-sec;
    font-size: 15px;
  }
}

.file-summary-section {
  text-align: left;
  margin-bottom: 32px;
  
  .section-title {
    font-size: 13px;
    font-weight: 600;
    color: #9aa0a6;
    text-transform: uppercase;
    margin-bottom: 12px;
    letter-spacing: 0.5px;
  }

  .file-pill-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    
    .file-pill {
      display: flex;
      align-items: center;
      background: #f1f3f4;
      padding: 6px 12px;
      border-radius: 16px;
      font-size: 13px;
      color: $text-main;
      
      .el-icon { margin-right: 6px; color: $text-sec; }
      .fname { max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .fsize { margin-left: 8px; color: $text-sec; font-size: 12px; }
    }
  }
}

.background-tasks-section {
  background: $bg-color;
  border-radius: 16px;
  padding: 24px;
  margin-bottom: 32px;
  
  .section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    
    .label { font-weight: 600; color: $text-main; font-size: 15px; }
    .value-badge { background: #fff; padding: 2px 8px; border-radius: 4px; font-size: 12px; color: $text-sec; font-weight: 500;}
  }

  .status-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(80px, 1fr));
    gap: 12px;
    
    .status-bubble {
      background: #fff;
      border-radius: 12px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      align-items: center;
      position: relative;
      overflow: hidden;
      transition: transform 0.2s;
      
      .bubble-val { font-size: 20px; font-weight: 600; margin-bottom: 4px; }
      .bubble-label { font-size: 11px; opacity: 0.8; }

      /* 状态颜色定义 */
      &.pending { 
        background: #fff8e1; color: #f9ab00; 
        .bubble-label { color: #e37400; }
      }
      &.processing { 
        background: #e8f0fe; color: #1967d2; 
        .bubble-label { color: #1967d2; }
        .pulse-ring {
          position: absolute; top:0; left:0; right:0; bottom:0;
          border: 2px solid rgba(25, 103, 210, 0.2);
          border-radius: 12px;
          animation: pulse-border 2s infinite;
        }
      }
      &.completed { 
        background: #e6f4ea; color: #137333; 
        .bubble-label { color: #137333; }
      }
      &.failed { 
        background: #fce8e6; color: #c5221f; 
        .bubble-label { color: #c5221f; }
      }
    }
  }
}

.gemini-tip-box {
  display: flex;
  align-items: flex-start;
  background: rgba(255, 255, 255, 0.6);
  border: 1px solid rgba(0,0,0,0.05);
  padding: 12px;
  border-radius: 12px;
  text-align: left;
  
  .tip-icon { margin-top: 2px; margin-right: 10px; color: $primary-color; }
  .tip-title { font-size: 13px; font-weight: 600; color: $text-main; margin-bottom: 2px; }
  .tip-text { font-size: 12px; color: $text-sec; line-height: 1.4; }
}

.action-footer {
  display: flex;
  justify-content: center;
  gap: 16px;
  
  .el-button {
    border-radius: 20px;
    padding: 10px 24px;
    height: auto;
    font-weight: 500;
  }
}
@keyframes scale-in { from { transform: scale(0); opacity: 0; } to { transform: scale(1); opacity: 1; } }
@keyframes check-pop { from { transform: scale(0.5); opacity: 0; } to { transform: scale(1); opacity: 1; } }
@keyframes pulse-border { 0% { box-shadow: 0 0 0 0 rgba(25, 103, 210, 0.4); } 70% { box-shadow: 0 0 0 6px rgba(25, 103, 210, 0); } 100% { box-shadow: 0 0 0 0 rgba(25, 103, 210, 0); } }
</style>