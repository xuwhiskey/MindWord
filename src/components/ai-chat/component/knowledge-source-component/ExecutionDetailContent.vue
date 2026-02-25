<template>
  <el-scrollbar>
    <div class="execution-details p-16">
      <template v-if="isWorkFlow(props.appType) && Array.isArray(props.detail)">
        <div v-for="(item, index) in arraySort(props.detail, 'index')" :key="index" class="gemini-step-card mb-12">
          
          <div class="step-header flex-between cursor" @click="item['show'] = !item['show']">
            <div class="flex align-center title-area">
              <el-icon class="toggle-icon mr-8" :class="{ 'is-active': item['show'] }"><CaretRight /></el-icon>
              <component :is="iconComponent(`${item.type}-icon`)" class="node-icon mr-12" :size="20" :item="item.info" />
              <span class="step-title">{{ item.name }}</span>
            </div>
            
            <div class="flex align-center meta-area">
              <span class="meta-tag" v-if="hasTokens(item)">{{ calcTokens(item) }} tokens</span>
              <span class="meta-tag">{{ item?.run_time?.toFixed(2) || 0.0 }}s</span>
              <el-icon :class="item.status === 200 ? 'color-success' : 'color-danger'" class="status-icon ml-8" :size="18">
                <component :is="item.status === 200 ? 'CircleCheck' : 'CircleClose'" />
              </el-icon>
            </div>
          </div>

          <el-collapse-transition>
            <div class="step-content" v-if="item['show']">
              <template v-if="item.status === 200">
                
                <div class="data-block" v-if="shouldShowInput(item)">
                  <h5 class="block-title">{{ $t('common.param.inputParam') }}</h5>
                  <div class="block-body">
                    <div v-if="item.question" class="mb-8">
                      <span class="label">{{ $t('chat.paragraphSource.question') }}:</span> {{ item.question }}
                    </div>
                    <div v-for="(f, i) in item.global_fields" :key="i" class="mb-8">
                      <span class="label">{{ f.label }}:</span> {{ f.value }}
                    </div>
                    <FileListBlock :list="item.document_list" type="doc" />
                    <FileListBlock :list="item.image_list" type="img" />
                    <FileListBlock :list="item.audio_list" type="audio" />
                  </div>
                </div>

                <template v-if="item.type == WorkflowType.SearchKnowledge">
                  <div class="data-block">
                    <h5 class="block-title">{{ $t('chat.executionDetails.searchResult') }}</h5>
                    <div class="block-body">
                      <template v-if="item.paragraph_list?.length">
                        <ParagraphCard 
                          v-for="(p, i) in arraySort(item.paragraph_list, 'similarity', true)" 
                          :key="i" 
                          :data="p" 
                          :content="p.content" 
                          :index="i" 
                          class="mini-card"
                        />
                      </template>
                      <span v-else class="text-gray">-</span>
                    </div>
                  </div>
                </template>

                <template v-if="[WorkflowType.AiChat, WorkflowType.Question, WorkflowType.Application].includes(item.type)">
                  <div class="data-block" v-if="item.type !== WorkflowType.Application && item.system">
                    <h5 class="block-title">{{ $t('views.application.form.roleSettings.label') }}</h5>
                    <div class="block-body pre-wrap">{{ item.system }}</div>
                  </div>
                  
                  <div class="data-block" v-if="item.type !== WorkflowType.Application && item.history_message?.length">
                    <h5 class="block-title">{{ $t('chat.history') }}</h5>
                    <div class="block-body">
                      <p v-for="(h, hi) in item.history_message" :key="hi" class="mb-4">
                         <span class="label">{{ h.role }}:</span> {{ h.content }}
                      </p>
                    </div>
                  </div>

                  <div class="data-block" v-if="item.type == WorkflowType.AiChat && item.reasoning_content">
                     <h5 class="block-title">{{ $t('views.applicationWorkflow.nodes.aiChatNode.think') }}</h5>
                     <div class="block-body pre-wrap text-gray">{{ item.reasoning_content }}</div>
                  </div>

                  <div class="data-block">
                    <h5 class="block-title">
                      {{ item.type == WorkflowType.Application ? $t('common.param.outputParam') : $t('chat.executionDetails.answer') }}
                    </h5>
                    <div class="block-body">
                       <MdPreview v-if="item.answer" editorId="preview-only" :modelValue="item.answer" style="background:none" noImgZoomIn />
                       <span v-else>-</span>
                    </div>
                  </div>
                </template>

                <div class="data-block" v-if="item.params || item.result_list || item.mcp_tool">
                   <h5 class="block-title">{{ $t('chat.executionDetails.details') }}</h5>
                   <div class="block-body">
                      <div v-if="item.mcp_tool" class="mb-4"><span class="label">Tool:</span> {{item.mcp_tool}}</div>
                      <div v-if="item.params" class="pre-wrap">{{ item.params }}</div>
                      <div v-if="item.result" class="pre-wrap">{{ item.result }}</div>
                   </div>
                </div>

              </template>
              <template v-else>
                 <div class="data-block error-block">
                    <h5 class="block-title text-danger">{{ $t('chat.executionDetails.errMessage') }}</h5>
                    <div class="block-body">{{ item.err_message || '-' }}</div>
                 </div>
              </template>
            </div>
          </el-collapse-transition>
        </div>
      </template>

      <div v-else-if="props.detail" class="simple-detail">
         </div>
    </div>
  </el-scrollbar>
</template>

<script setup lang="ts">
import { defineAsyncComponent } from 'vue'
import { arraySort } from '@/utils/array'
import { iconComponent } from '@/workflow/icons/utils'
import { WorkflowType } from '@/enums/application'
import { isWorkFlow } from '@/utils/application'

// 异步组件避免循环依赖
const ParagraphCard = defineAsyncComponent(() => import('./ParagraphCard.vue'))
// 提取的小组件：文件列表
const FileListBlock = defineAsyncComponent({
  template: `
    <div v-if="list?.length" class="mt-8">
      <el-space wrap>
        <template v-for="(f, i) in list" :key="i">
          <div v-if="type === 'img'" class="media-item"><el-image :src="f.url" fit="cover" /></div>
          <div v-else-if="type === 'audio'" class="media-item"><audio :src="f.url" controls /></div>
          <div v-else class="file-chip"><span class="ellipsis">{{ f.name }}</span></div>
        </template>
      </el-space>
    </div>
  `,
  props: ['list', 'type']
})

const props = defineProps<{ detail?: any, appType?: string }>()

const hasTokens = (item: any) => [WorkflowType.Question, WorkflowType.AiChat, WorkflowType.Application].includes(item.type)
const calcTokens = (item: any) => (item?.message_tokens || 0) + (item?.answer_tokens || 0)
const shouldShowInput = (item: any) => [WorkflowType.Start, WorkflowType.Application].includes(item.type)
</script>

<style lang="scss" scoped>
.execution-details {
  max-height: calc(100vh - 200px);
  background-color: #fff;
}

.gemini-step-card {
  border: 1px solid #e0e0e0;
  border-radius: 16px;
  overflow: hidden;
  transition: all 0.2s;

  &:hover { border-color: #bdbdbd; }

  .step-header {
    padding: 12px 16px;
    background: #fff;
    &:hover { background-color: #f8f9fa; }
    
    .toggle-icon { transition: transform 0.2s; color: #757575; &.is-active { transform: rotate(90deg); } }
    .step-title { font-weight: 500; color: #1f1f1f; font-size: 14px; }
    
    .meta-tag {
      background: #f1f3f4;
      color: #5f6368;
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 12px;
      margin-left: 8px;
    }
  }

  .step-content {
    padding: 0 16px 16px;
    background: #fff;
    border-top: 1px solid #f0f0f0;
  }
}

.data-block {
  margin-top: 12px;
  background: #f8f9fa;
  border-radius: 12px;
  padding: 12px;

  .block-title {
    font-size: 12px;
    color: #5f6368;
    margin-bottom: 8px;
    font-weight: 600;
  }

  .block-body {
    font-size: 13px;
    color: #333;
    line-height: 1.6;
    
    .label { color: #5f6368; font-weight: 500; margin-right: 4px; }
  }
  
  &.error-block { background: #fce8e6; }
}

.mini-card {
  margin-bottom: 8px;
  :deep(.gemini-card) { box-shadow: none; border: 1px solid #e0e0e0; }
}

:deep(.media-item) {
  img { width: 40px; height: 40px; border-radius: 8px; }
  audio { height: 32px; }
}
:deep(.file-chip) {
  background: #fff; border: 1px solid #ddd; padding: 4px 8px; border-radius: 8px; font-size: 12px;
}
</style>