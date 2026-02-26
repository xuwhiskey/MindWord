<template>
  <div class="gemini-upload-container">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
      
      <el-form-item prop="autoParse" class="ai-feature-item">
        <div class="gemini-insight-card">
          <div class="icon-wrapper">
             <el-icon class="sparkle-icon"><InfoFilled /></el-icon>
          </div>
          <div class="content-wrapper">
            <span class="title">AI 智能解析已就绪</span>
            <span class="desc">系统将自动识别文档结构，提取关键内容。</span>
          </div>
        </div>
      </el-form-item>
      
      <el-form-item label="上传文档" prop="files" class="upload-item">
        <el-upload
          ref="uploadRef"
          class="gemini-uploader"
          :file-list="fileList"
          :auto-upload="false"
          :on-change="handleFileChange"
          :on-remove="handleFileRemove"
          :before-upload="beforeUpload"
          multiple
          drag
        >
          <div class="upload-inner-content">
            <div class="cloud-icon-box">
              <el-icon class="upload-icon"><upload-filled /></el-icon>
            </div>
            <div class="text-group">
              <div class="main-text">拖拽文件至此，或 <span class="highlight">点击上传</span></div>
              <div class="sub-text">支持 PDF, Word, Excel, TXT, Markdown (最大 10MB)</div>
            </div>
          </div>
        </el-upload>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, InfoFilled } from '@element-plus/icons-vue'
import type { FormInstance, UploadFile, UploadFiles } from 'element-plus'

// --- 逻辑代码保持不变，与原版一致 ---
const formRef = ref<FormInstance>()
const uploadRef = ref()

const form = reactive({
  autoParse: true,
  files: [] as UploadFile[]
})

const fileList = ref<UploadFile[]>([])

const emit = defineEmits<{
  'files-changed': [files: UploadFiles]
}>()

const rules = {
  files: [
    { required: true, message: '请上传至少一个文件', trigger: 'change' }
  ]
}

const isFileValid = (file: UploadFile): boolean => {
  const fileName = file.name || ''
  const isMd = fileName.toLowerCase().endsWith('.md')
  const isValidType = isMd || ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'text/plain', 'text/markdown'].includes(file.raw?.type || '')
  const isLt10M = (file.size || 0) / 1024 / 1024 < 10
  if (!isValidType) {
    ElMessage.error(`文件 "${fileName}" 格式不支持，仅支持 PDF, Word, Excel, TXT, Markdown`)
    return false
  }
  if (!isLt10M) {
    ElMessage.error(`文件 "${fileName}" 超过 10MB 限制`)
    return false
  }
  return true
}

const handleFileChange = (file: UploadFile, files: UploadFiles) => {
  if (!isFileValid(file)) {
    const filtered = files.filter(f => f.uid !== file.uid)
    fileList.value = filtered
    form.files = filtered
    emit('files-changed', filtered)
    return
  }
  fileList.value = files
  form.files = files
  emit('files-changed', files)
}

const handleFileRemove = (file: UploadFile, files: UploadFiles) => {
  fileList.value = files
  form.files = files
}

const beforeUpload = (file: UploadFile) => {
  const fileName = (file as any).name || ''
  const isMd = fileName.toLowerCase().endsWith('.md')
  const isValidType = isMd || ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'text/plain', 'text/markdown'].includes(file.raw?.type || '')
  const isLt10M = (file.size || 0) / 1024 / 1024 < 10

  if (!isValidType) {
    ElMessage.error('抱歉，不支持该文件格式')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('文件大小需小于 10MB')
    return false
  }
  return true
}

const validate = async () => {
  if (!formRef.value) return false
  try {
    await formRef.value.validate()
    return fileList.value.length > 0
  } catch (error) {
    return false
  }
}

defineExpose({
  validate
})
</script>

<style lang="scss" scoped>
/* 定义 Gemini 风格变量 */
$gemini-blue: #1a73e8;
$gemini-purple: #8e24aa;
$gemini-gradient: linear-gradient(135deg, #4285f4 0%, #9c27b0 100%);
$bg-soft: #f8fafd;
$card-radius: 16px;
$transition-curve: cubic-bezier(0.4, 0, 0.2, 1);

.gemini-upload-container {
  max-width: 600px;
  margin: 0 auto;
  padding: 24px;
  background: #ffffff;
  border-radius: 24px;
  /* 只有极其轻微的阴影，保持干净 */
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.02);
  font-family: 'Google Sans', 'Roboto', sans-serif;

  :deep(.el-form-item__label) {
    font-weight: 500;
    color: #3c4043;
    margin-bottom: 8px;
  }
}

/* 1. 智能解析卡片样式 */
.gemini-insight-card {
  display: flex;
  align-items: flex-start;
  padding: 16px;
  border-radius: $card-radius;
  /* 典型的 Gemini 浅色渐变背景 */
  background: linear-gradient(105deg, #e8f0fe 0%, #f3e5f5 100%);
  border: 1px solid rgba(255, 255, 255, 0.5);
  transition: transform 0.3s $transition-curve;

  &:hover {
    transform: translateY(-1px);
  }

  .icon-wrapper {
    margin-right: 12px;
    margin-top: 2px;
    
    .sparkle-icon {
      font-size: 20px;
      /* 图标使用渐变色填充 */
      background: $gemini-gradient;
      -webkit-background-clip: text;
      background-clip: text;
      color: transparent; 
      /* Fallback color */
      color: $gemini-blue; 
      
      @supports (-webkit-background-clip: text) {
        color: transparent;
      }
    }
  }

  .content-wrapper {
    display: flex;
    flex-direction: column;
    
    .title {
      font-size: 14px;
      font-weight: 600;
      color: #1f1f1f;
      margin-bottom: 4px;
    }
    
    .desc {
      font-size: 13px;
      color: #5f6368;
      line-height: 1.4;
    }
  }
}

/* 2. 上传组件深度定制 */
.gemini-uploader {
  width: 100%;
  
  :deep(.el-upload) {
    width: 100%;
  }

  /* 覆盖 Element Plus 默认的拖拽框样式 */
  :deep(.el-upload-dragger) {
    width: 100%;
    height: auto;
    min-height: 180px;
    background-color: $bg-soft;
    border: 2px dashed #e0e0e0;
    border-radius: $card-radius;
    transition: all 0.3s $transition-curve;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: visible; 

    &:hover {
      border-color: #4285f4;
      background-color: #f1f5fc;
      
      .cloud-icon-box {
        transform: scale(1.1) rotate(5deg);
        background: #e8f0fe;
        color: #1967d2;
      }
    }

    &.is-dragover {
      background-color: #e8f0fe;
      border-color: #1967d2;
    }
  }
}

.upload-inner-content {
  padding: 30px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  
  .cloud-icon-box {
    width: 56px;
    height: 56px;
    border-radius: 50%;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 16px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
    transition: all 0.3s $transition-curve;
    
    .upload-icon {
      font-size: 28px;
      color: #5f6368;
    }
  }

  .text-group {
    .main-text {
      font-size: 15px;
      color: #3c4043;
      margin-bottom: 8px;
      
      .highlight {
        color: $gemini-blue;
        font-weight: 600;
        cursor: pointer;
        position: relative;
        
        &::after {
          content: '';
          position: absolute;
          bottom: -2px;
          left: 0;
          width: 100%;
          height: 1px;
          background: currentColor;
          opacity: 0.3;
        }
      }
    }
    
    .sub-text {
      font-size: 12px;
      color: #9aa0a6;
    }
  }
}

/* 3. 文件列表样式微调 (可选，如果想让列表也变好看) */
:deep(.el-upload-list__item) {
  border-radius: 8px;
  margin-top: 8px;
  background-color: #ffffff;
  border: 1px solid #f1f3f4;
  
  &:hover {
    background-color: #f8f9fa;
  }
}


@keyframes sparkle-pulse {
  0% { opacity: 0.8; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.1); }
  100% { opacity: 0.8; transform: scale(1); }
}

.sparkle-icon {
  animation: sparkle-pulse 3s infinite ease-in-out;
}
</style>