<template>
  <div class="chat-knowledge-source">
    <div class="flex align-center mt-16 mb-12" v-if="shouldShowKnowledgeSource">
      <span class="text-secondary font-bold">{{ $t('chat.KnowledgeSource.title') }}</span>
      <el-divider direction="vertical" class="mx-8" />
      <el-button type="primary" bg text round size="small" @click="openParagraph(data)">
        <AppIcon iconName="app-reference-outlined" class="mr-4"></AppIcon>
        {{ $t('chat.KnowledgeSource.referenceParagraph') }}
        <span class="ml-4 font-bold">{{ getReferenceCount() }}</span>
      </el-button>
    </div>

    <div v-if="shouldShowKnowledgeSource && uniqueParagraphList?.length">
      <el-row :gutter="12">
        <template v-for="(item, index) in uniqueParagraphList" :key="index">
          <el-col :span="12" :xs="24" class="mb-12">
            <div class="gemini-source-card">
              <div class="card-header mb-8">
                <div class="flex align-center overflow-hidden">
                  <img :src="getImgUrl(item?.document_name)" alt="" class="doc-icon mr-8" />
                  <span class="file-name ellipsis" :title="item?.document_name">{{ item?.document_name || '未知文档' }}</span>
                </div>
                <el-button 
                  v-if="canDownload(item)" 
                  link 
                  type="primary" 
                  class="download-btn"
                  @click="downloadFile(item)"
                >
                  <el-icon><Download /></el-icon>
                </el-button>
              </div>
              
              <div class="card-footer flex-between">
                <div class="flex align-center overflow-hidden mr-8">
                  <span class="label">库:</span>
                  <span class="value ellipsis" :title="getKbName(item)">{{ getKbName(item) }}</span>
                </div>
                <div class="similarity-tag">
                  {{ formatSimilarity(item?.similarity) }}
                </div>
              </div>
            </div>
          </el-col>
        </template>
      </el-row>
    </div>

    <el-dialog
      class="gemini-dialog"
      :title="dialogTitle"
      v-model="dialogVisible"
      destroy-on-close
      append-to-body
      align-center
      width="800px"
      :close-on-click-modal="false"
    >
      <component
        :is="currentComponent"
        :detail="currentChatDetail"
        :appType="appType"
      ></component>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { cloneDeep } from 'lodash'
import ExecutionDetailContent from './ExecutionDetailContent.vue'
import ParagraphDocumentContent from './ParagraphDocumentContent.vue'
import ParagraphSourceContent from './ParagraphSourceContent.vue'
import { arraySort } from '@/utils/array'
import { getImgUrl, getFileUrl } from '@/utils/common'
import { t } from '@/locales'
import { MsgInfo } from '@/utils/message'

const props = defineProps({
  data: { type: Object, default: () => ({}) },
  type: { type: String, default: '' },
  appType: { type: String, default: '' },
  executionIsRightPanel: Boolean,
  application: { type: Object, default: () => ({}) },
})

const emit = defineEmits(['openExecutionDetail', 'openParagraph', 'openParagraphDocument'])
const dialogVisible = ref(false)
const dialogTitle = ref('')
const currentComponent = shallowRef<any>(null)
const currentChatDetail = ref<any>(null)

// 逻辑简化
const shouldShowKnowledgeSource = computed(() => {
  // 工作流中知识库检索节点的 show_knowledge 开关控制
  if (props.data?.show_knowledge === false) return false
  if (['log', 'debug-ai-chat'].includes(props.type)) return true
  if (props.type === 'ai-chat') {
    const list = props.data?.paragraph_list || props.data?.references || []
    return (props.data?.reference_count > 0) || (list.length > 0)
  }
  return props.application?.show_source
})

const canDownload = (item: any) => {
  return item?.source_file || item?.meta?.source_file || item?.meta?.source_url || (item?.document_id && item?.knowledge_id)
}

const getKbName = (item: any) => item?.knowledge_name || item?.knowledge_id || '未知知识库'

const formatSimilarity = (val: number) => val != null ? `${(val * 100).toFixed(1)}%` : '0%'

// 统一构建下载链接并下载
async function downloadFile(item: any) {
  let url = ''
  let name = item.document_name || 'download'

  if (item?.source_file) url = getFileUrl(item.source_file)
  else if (item?.meta?.source_file) url = getFileUrl(item.meta.source_file)
  else if (item?.meta?.source_url) url = item.meta.source_url
  else if (item?.document_id && item?.knowledge_id) {
    url = `/admin/api/workspace/default/knowledge/${item.knowledge_id}/document/${item.document_id}/download_source_file`
  } 
  
  if (url) {
    const link = document.createElement('a')
    link.href = url
    link.download = name
    if(url.includes('/admin/api')) link.setAttribute('data-auth', 'true')
    link.click()
  } else {
    MsgInfo('无法下载文件：缺少文件信息')
  }
}

const getReferenceCount = () => {
  if (props.data.reference_count != null) return props.data.reference_count
  return (props.data.paragraph_list || props.data.references || []).length
}

const uniqueParagraphList = computed(() => {
  const list = props.data.paragraph_list || props.data.references || []
  const seen = new Set()
  return list.filter((p: any) => {
    const key = p.document_name?.trim() || p.title?.trim()
    if (!key || seen.has(key)) return false
    seen.add(key)
    if (typeof p.meta === 'string') {
      try { p.meta = JSON.parse(p.meta) } catch {}
    }
    return true
  })
})

function openParagraph(row: any) {
  dialogTitle.value = t('chat.KnowledgeSource.title')
  const obj = cloneDeep(row)
  obj.paragraph_list = arraySort(obj.paragraph_list || obj.references || [], 'similarity', true)

  if (props.executionIsRightPanel) {
    emit('openParagraph')
  } else {
    currentComponent.value = ParagraphSourceContent
    currentChatDetail.value = obj
    dialogVisible.value = true
  }
}
</script>

<style lang="scss" scoped>
.chat-knowledge-source {
  .text-secondary { color: #5f6368; font-size: 13px; }
  
  .gemini-source-card {
    background-color: #f8f9fa;
    border-radius: 12px;
    padding: 12px;
    transition: all 0.2s ease;
    border: 1px solid transparent;

    &:hover {
      background-color: #fff;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
      border-color: #e0e0e0;
      .download-btn { opacity: 1; }
    }

    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      height: 24px;
      
      .doc-icon { width: 16px; height: 16px; object-fit: contain; }
      .file-name { font-size: 13px; font-weight: 500; color: #1f1f1f; }
      .download-btn { opacity: 0; transition: opacity 0.2s; padding: 4px; height: auto;}
    }

    .card-footer {
      font-size: 12px;
      .label { color: #757575; margin-right: 4px; }
      .value { color: #444746; max-width: 100px; }
      
      .similarity-tag {
        background-color: #e6f4ea;
        color: #137333;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 11px;
        font-weight: 500;
      }
    }
  }
}

:deep(.gemini-dialog) {
  border-radius: 24px;
  overflow: hidden;
  .el-dialog__header {
    margin-right: 0;
    padding: 20px 24px;
    border-bottom: 1px solid #f0f0f0;
  }
  .el-dialog__body { padding: 0; }
}
</style>