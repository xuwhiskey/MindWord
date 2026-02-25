<template>
  <div class="gemini-rules-container">
    <div class="rules-header">
      <h3 class="title">处理策略配置</h3>
      <p class="subtitle">自定义文档分块与AI解析规则，以获得最佳检索效果。</p>
    </div>
    
    <div class="rules-card">
      <el-form ref="formRef" :model="form" label-position="top">
        
        <div class="params-row">
          <el-form-item label="分块大小 (Chunk Size)" class="flex-item">
            <div class="slider-wrapper">
              <el-slider 
                v-model="form.chunkSize" 
                :min="100" :max="2000" :step="50" 
                :show-tooltip="false"
              />
              <div class="input-display">
                <el-input-number 
                  v-model="form.chunkSize" 
                  :min="100" :max="2000" :step="100" 
                  controls-position="right"
                  size="small"
                />
                <span class="unit">Chars</span>
              </div>
            </div>
            <div class="help-text">每个文本块包含的字符数量。</div>
          </el-form-item>
  
          <el-form-item label="分块重叠 (Overlap)" class="flex-item">
            <div class="slider-wrapper">
              <el-slider 
                v-model="form.chunkOverlap" 
                :min="0" :max="500" :step="10" 
                :show-tooltip="false"
              />
              <div class="input-display">
                <el-input-number 
                  v-model="form.chunkOverlap" 
                  :min="0" :max="500" :step="50" 
                  controls-position="right"
                  size="small"
                />
                <span class="unit">Chars</span>
              </div>
            </div>
             <div class="help-text">相邻分块之间的重叠字符数，防止上下文丢失。</div>
          </el-form-item>
        </div>
        
        <el-divider border-style="dashed" />

        <el-form-item label="AI 增强能力">
          <div class="feature-cards-grid">
            <div 
              class="feature-card" 
              :class="{ active: form.generateQuestions }"
              @click="form.generateQuestions = !form.generateQuestions"
            >
              <div class="card-check">
                <el-icon v-if="form.generateQuestions"><Select /></el-icon>
              </div>
              <div class="card-icon blue-bg">
                <el-icon><ChatLineRound /></el-icon>
              </div>
              <div class="card-content">
                <div class="card-title">Q&A 生成</div>
                <div class="card-desc">AI 自动为文本块生成相关问题，提高检索匹配率。</div>
              </div>
            </div>

            <div 
              class="feature-card" 
              :class="{ active: form.vectorize }"
              @click="form.vectorize = !form.vectorize"
            >
              <div class="card-check">
                <el-icon v-if="form.vectorize"><Select /></el-icon>
              </div>
              <div class="card-icon purple-bg">
                <el-icon><Cpu /></el-icon>
              </div>
              <div class="card-content">
                <div class="card-title">Embedding 向量化</div>
                <div class="card-desc">将文本转换为向量数据，启用语义检索能力。</div>
              </div>
            </div>
          </div>
        </el-form-item>
      </el-form>
      
      <div class="preview-section mt-32">
        <div class="section-label">待处理文件队列</div>
        <div class="table-wrapper">
          <el-table 
            :data="fileList" 
            style="width: 100%" 
            :header-cell-style="{ background: '#f8fafd', color: '#5f6368', fontWeight: 500 }"
          >
            <el-table-column prop="name" label="文件名" min-width="200">
               <template #default="{ row }">
                 <div class="file-name-cell">
                   <el-icon class="file-icon"><Document /></el-icon>
                   <span class="text">{{ row.name }}</span>
                 </div>
               </template>
            </el-table-column>
            <el-table-column prop="size" label="大小" width="100">
              <template #default="scope">
                <span class="text-secondary">{{ formatFileSize(scope.row.size) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="type" label="类型" width="90">
               <template #default="{ row }">
                 <span class="type-tag">{{ row.type }}</span>
               </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="scope">
                 <div class="status-badge uploaded">
                  <span class="dot"></span>
                  待导入
                </div>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </div>
    
    <div class="footer-actions">
      <div class="left-action">
         <el-button link @click="emit('goBack')" :disabled="loading">取消操作</el-button>
      </div>
      <div class="right-actions">
        <el-button @click="emit('prev')" :disabled="loading" round>上一步</el-button>
        <el-button 
          @click="handleImport" 
          type="primary" 
          :loading="loading" 
          round
          class="submit-btn"
        >
          {{ loading ? '处理中...' : '开始导入' }}
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch, computed } from 'vue'
import { Document, Select, ChatLineRound, Cpu } from '@element-plus/icons-vue'
import type { FormInstance } from 'element-plus'
import { ElMessage } from 'element-plus'

const props = defineProps<{ files: any[] }>()

// 修改点：增加了 'success' 事件定义，可以传递数据给父组件
const emit = defineEmits<{
  goBack: []
  prev: []
  submit: [data: any] // 更新 submit 事件的类型定义
  success: [result: any] // 新增 success 事件用于跳转
  complete: []
}>()

const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
  chunkSize: 500,
  chunkOverlap: 50,
  generateQuestions: true,
  vectorize: true
})

const fileList = ref<any[]>([])

// 计算属性等保持不变...
const isAllCompleted = computed(() => {
  return fileList.value.length > 0 && fileList.value.every(file => file.status === 'completed')
})

const isAllUploaded = computed(() => {
  return fileList.value.length > 0 && fileList.value.every(file => 
    ['uploaded', 'processing', 'completed', 'failed'].includes(file.status)
  )
})

// === 核心修复：处理导入逻辑 ===
const handleImport = async () => {
  if (!formRef.value) return
  
  // 1. 简单的表单校验 (如果有 rules)
  // await formRef.value.validate()
  
  if (fileList.value.length === 0) {
    ElMessage.warning('没有可导入的文件')
    return
  }

  // 2. 开启 Loading 状态
  loading.value = true
  
  try {
    // 模拟 API 请求延迟 (实际项目中这里调用 API)
    await new Promise(resolve => setTimeout(resolve, 1500))

    // 3. 构建传递给结果页的数据
    const resultData = {
      message: '文档导入成功，后台处理中',
      documents: fileList.value, // 传递当前文件列表
      backgroundTasks: {
        total: fileList.value.length,
        pending: fileList.value.length,
        processing: 0,
        completed: 0,
        failed: 0,
        tasks: []
      }
    }

    // 4. 触发成功事件，通知父组件跳转
    // 注意：父组件需要监听 @success 或 @submit 来切换到 SuccessResult 组件
    emit('success', resultData)
    
    // 兼容旧逻辑，如果有组件监听 submit
    emit('submit', resultData) 

  } catch (error) {
    ElMessage.error('导入失败，请重试')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// ...其余辅助函数保持不变
const updateFileList = () => {
  if (props.files && props.files.length > 0) {
    fileList.value = props.files.map((file: any) => ({
      ...file,
      status: 'uploaded',
      progress: 0,
      progressText: '等待处理',
      type: getFileType(file.name),
      size: file.size || 0
    }))
  }
}

const getFileType = (filename: string) => {
  const extension = filename.split('.').pop()?.toLowerCase()
  const typeMap: { [key: string]: string } = {
    'pdf': 'PDF', 'docx': 'DOCX', 'txt': 'TXT', 'md': 'MD'
  }
  return typeMap[extension || ''] || 'FILE'
}

const updateFileStatus = (fileName: string, status: string, progress?: number, progressText?: string) => {
  const file = fileList.value.find(f => f.name === fileName)
  if (file) {
    file.status = status
    if (progress !== undefined) file.progress = progress
    if (progressText !== undefined) file.progressText = progressText
  }
}

const formatFileSize = (bytes: number) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    uploaded: '已就绪',
    processing: '处理中',
    completed: '已完成',
    failed: '失败',
  }
  return map[status] || status
}

const getRules = () => form
const getFileStatus = (fileName: string) => fileList.value.find(f => f.name === fileName)

defineExpose({ loading, getRules, updateFileStatus, getFileStatus })

onMounted(() => updateFileList())
watch(() => props.files, updateFileList, { deep: true })
</script>

<style lang="scss" scoped>
/* Gemini Theme Variables */
$bg-color: #f8fafd;
$card-radius: 16px;
$primary-blue: #1a73e8;
$text-primary: #202124;
$text-secondary: #5f6368;

.gemini-rules-container {
  max-width: 800px;
  margin: 0 auto;
  padding-bottom: 80px; /* Space for footer */
  
  .rules-header {
    margin-bottom: 24px;
    text-align: center;
    
    .title { font-size: 22px; font-weight: 500; margin-bottom: 8px; color: $text-primary; }
    .subtitle { color: $text-secondary; font-size: 14px; }
  }
  
  .rules-card {
    background: #fff;
    border-radius: $card-radius;
    padding: 32px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.03);
  }
}

/* Form Styles */
.params-row {
  display: flex;
  gap: 32px;
  margin-bottom: 16px;
  
  .flex-item { flex: 1; }
  
  .slider-wrapper {
    display: flex;
    align-items: center;
    gap: 16px;
    
    .el-slider { flex: 1; }
    .input-display {
      display: flex;
      align-items: center;
      gap: 4px;
      .unit { font-size: 12px; color: $text-secondary; }
    }
  }
  
  .help-text {
    font-size: 12px;
    color: #9aa0a6;
    margin-top: 4px;
  }
}

/* Feature Cards (Checkbox Replacement) */
.feature-cards-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  
  .feature-card {
    border: 1px solid #e0e0e0;
    border-radius: 12px;
    padding: 16px;
    display: flex;
    align-items: flex-start;
    cursor: pointer;
    transition: all 0.2s ease;
    position: relative;
    background: #fff;
    
    &:hover { background: #f8fafd; border-color: #d2e3fc; }
    
    &.active {
      border-color: $primary-blue;
      background: #e8f0fe;
      
      .card-check {
        border-color: $primary-blue;
        background: $primary-blue;
        color: #fff;
      }
    }
    
    .card-check {
      position: absolute;
      top: 12px;
      right: 12px;
      width: 20px;
      height: 20px;
      border: 2px solid #dadce0;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      transition: all 0.2s;
    }
    
    .card-icon {
      width: 40px;
      height: 40px;
      border-radius: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-right: 16px;
      font-size: 20px;
      
      &.blue-bg { background: #e8f0fe; color: #1967d2; }
      &.purple-bg { background: #f3e5f5; color: #9c27b0; }
    }
    
    .card-content {
      flex: 1;
      .card-title { font-weight: 600; font-size: 14px; margin-bottom: 4px; color: $text-primary; }
      .card-desc { font-size: 12px; color: $text-secondary; line-height: 1.4; }
    }
  }
}

/* Table Styles */
.preview-section {
  .section-label { font-size: 14px; font-weight: 600; margin-bottom: 12px; color: $text-secondary; }
  .table-wrapper {
    border: 1px solid #f1f3f4;
    border-radius: 8px;
    overflow: hidden;
  }
  
  .file-name-cell {
    display: flex;
    align-items: center;
    .file-icon { margin-right: 8px; color: #5f6368; }
    .text { font-weight: 500; color: $text-primary; }
  }
  
  .text-secondary { color: $text-secondary; font-size: 13px; }
  
  .type-tag {
    background: #f1f3f4;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
    color: #5f6368;
  }
  
  .status-badge {
    display: inline-flex;
    align-items: center;
    font-size: 13px;
    
    .dot { width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }
    
    &.uploaded { color: $text-secondary; .dot { background: #dadce0; } }
    &.completed { color: #137333; .dot { background: #34a853; } }
    &.failed { color: #c5221f; .dot { background: #ea4335; } }
  }
}

/* Footer Actions */
.footer-actions {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(10px);
  border-top: 1px solid #e0e0e0;
  padding: 16px 32px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  z-index: 100;
  
  .right-actions {
    display: flex;
    gap: 12px;
    
    .submit-btn {
      background: linear-gradient(135deg, #4285f4 0%, #34a853 100%);
      border: none;
      padding-left: 32px;
      padding-right: 32px;
      
      &:hover { opacity: 0.9; }
    }
  }
}
</style>