<template>
  <div class="chat-document-files" v-if="fileList.length > 0">
    <div class="flex align-center mt-16 mb-12">
      <el-icon class="mr-4" :size="16" color="#5f6368"><FolderOpened /></el-icon>
      <span class="text-secondary font-bold">生成的文档</span>
      <el-divider direction="vertical" class="mx-8" />
      <span class="text-secondary">{{ fileList.length }} 个文件</span>
    </div>

    <el-row :gutter="12">
      <el-col v-for="(file, index) in fileList" :key="index" :span="12" :xs="24" class="mb-12">
        <div class="doc-file-card" @click="downloadFile(file)">
          <div class="card-body">
            <div class="file-icon-wrapper" :class="file.ext">
              <el-icon :size="20"><Document /></el-icon>
            </div>
            <div class="file-info">
              <span class="file-name ellipsis" :title="file.displayName">{{ file.displayName }}</span>
              <span class="file-type">{{ file.ext.toUpperCase() }} 文件</span>
            </div>
            <el-icon class="download-icon" :size="16"><Download /></el-icon>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Download, Document, FolderOpened } from '@element-plus/icons-vue'

const props = defineProps({
  documentPaths: { type: Array as () => Array<string | { path: string; name: string }>, default: () => [] },
})

interface DocFile {
  path: string
  name: string
  displayName: string
  ext: string
}

const fileList = computed<DocFile[]>(() => {
  return (props.documentPaths || [])
    .filter((item: any) => item)
    .map((item: any) => {
      // Support both string paths and {path, name} objects
      const path = typeof item === 'string' ? item : item.path
      const originalName = typeof item === 'string' ? '' : (item.name || '')
      const filename = path.split('/').pop() || path
      const ext = filename.includes('.') ? filename.split('.').pop()!.toLowerCase() : ''
      const displayName = originalName || (ext ? `生成文档.${ext}` : filename)
      return { path, name: filename, displayName, ext }
    })
})

function downloadFile(file: DocFile) {
  const link = document.createElement('a')
  link.href = file.path
  link.download = file.name
  link.target = '_blank'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}
</script>

<style lang="scss" scoped>
.chat-document-files {
  .text-secondary {
    color: #5f6368;
    font-size: 13px;
  }

  .doc-file-card {
    background-color: #f0f4f9;
    border-radius: 12px;
    padding: 12px 16px;
    cursor: pointer;
    transition: all 0.2s ease;
    border: 1px solid transparent;

    &:hover {
      background-color: #e3eaf3;
      border-color: #c5d4e8;
      .download-icon {
        opacity: 1;
        color: var(--el-color-primary);
      }
    }

    .card-body {
      display: flex;
      align-items: center;
      gap: 12px;

      .file-icon-wrapper {
        width: 36px;
        height: 36px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        background-color: #e8eaed;
        color: #5f6368;

        &.xlsx, &.xls, &.csv {
          background-color: #e6f4ea;
          color: #137333;
        }
        &.docx, &.doc {
          background-color: #e8f0fe;
          color: #1967d2;
        }
        &.pdf {
          background-color: #fce8e6;
          color: #c5221f;
        }
      }

      .file-info {
        flex: 1;
        overflow: hidden;

        .file-name {
          display: block;
          font-size: 13px;
          font-weight: 500;
          color: #1f1f1f;
          line-height: 1.4;
        }

        .file-type {
          display: block;
          font-size: 11px;
          color: #757575;
          margin-top: 2px;
        }
      }

      .download-icon {
        flex-shrink: 0;
        opacity: 0.4;
        color: #5f6368;
        transition: all 0.2s;
      }
    }
  }
}
</style>
