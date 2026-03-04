<template>
  <div class="item-content mb-16 lighter">
    <template v-for="(answer_text, index) in answer_text_list" :key="index">
      <div class="avatar mr-8" v-if="showAvatar">
        <img v-if="application.avatar" :src="application.avatar" height="28px" width="28px"/>
        <LogoIcon v-else height="28px" width="28px"/>
      </div>
      <div
        class="content gemini-answer-bubble"
        @mouseup="openControl"
        :style="{
          'padding-right': showUserAvatar ? 'var(--padding-left)' : '0',
        }"
      >
        <div class="answer-wrapper mb-8">
          <MdRenderer
            v-if="
              (chatRecord.write_ed === undefined || chatRecord.write_ed === true) &&
              answer_text.length == 0
            "
            :source="$t('chat.tip.answerMessage')"
          ></MdRenderer>

          <template v-else-if="answer_text.length > 0">
            <MdRenderer
              v-for="(answer, index) in answer_text"
              :key="index"
              :chat_record_id="answer.chat_record_id"
              :child_node="answer.child_node"
              :runtime_node_id="answer.runtime_node_id"
              :reasoning_content="answer.reasoning_content"
              :disabled="type == 'log'"
              :source="answer.content"
              :send-message="chatMessage"
            ></MdRenderer>
          </template>

          <p v-else-if="chatRecord.is_stop" style="margin: 0.5rem 0; color: #666;">
            {{ $t('chat.tip.stopAnswer') }}
          </p>

          <p v-else style="margin: 0.5rem 0">
            {{ $t('chat.tip.answerLoading') }} <span class="dotting"></span>
          </p>

          <KnowledgeSourceComponent
            :data="chatRecord"
            :application="application"
            :type="type"
            :appType="application.type"
            :executionIsRightPanel="props.executionIsRightPanel"
            @open-execution-detail="emit('openExecutionDetail')"
            @openParagraph="emit('openParagraph')"
            @openParagraphDocument="(val: string) => emit('openParagraphDocument', val)"
            v-if="showSource(chatRecord) && index === (chatRecord.answer_text_list?.length || 0) - 1"
          />

          <DocumentFilesComponent
            :documentPaths="chatRecord.document_paths"
            v-if="showSource(chatRecord) && chatRecord.document_paths?.length && index === (chatRecord.answer_text_list?.length || 0) - 1"
          />
        </div>
      </div>
    </template>

    <div
      class="content"
      :style="{
        'padding-left': showAvatar ? 'var(--padding-left)' : '0',
        'padding-right': showUserAvatar ? 'var(--padding-left)' : '0',
      }"
    >
      <OperationButton
        :type="type"
        :application="application"
        :chatRecord="chatRecord"
        @update:chatRecord="(event: any) => emit('update:chatRecord', event)"
        :loading="loading"
        :start-chat="startChat"
        :stop-chat="stopChat"
        :regenerationChart="regenerationChart"
      ></OperationButton>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import KnowledgeSourceComponent from '@/components/ai-chat/component/knowledge-source-component/index.vue'
import DocumentFilesComponent from '@/components/ai-chat/component/document-files-component/index.vue'
import MdRenderer from '@/components/markdown/MdRenderer.vue'
import OperationButton from '@/components/ai-chat/component/operation-button/index.vue'
import { type chatType } from '@/api/type/application'
import bus from '@/bus'

const props = defineProps<{
  chatRecord: chatType
  application: any
  loading: boolean
  sendMessage: (question: string, other_params_data?: any, chat?: chatType) => Promise<boolean>
  chatManagement: any
  type: 'log' | 'ai-chat' | 'debug-ai-chat'
  executionIsRightPanel?: boolean
}>()

const emit = defineEmits([
  'update:chatRecord',
  'openExecutionDetail',
  'openParagraph',
  'openParagraphDocument',
])

const showAvatar = computed(() => {
  return props.application.show_avatar == undefined ? true : props.application.show_avatar
})
const showUserAvatar = computed(() => {
  return props.application.show_user_avatar == undefined ? true : props.application.show_user_avatar
})

const chatMessage = (question: string, type: 'old' | 'new', other_params_data?: any) => {
  if (type === 'old') {
    if (props.chatRecord.answer_text_list) {
      add_answer_text_list(props.chatRecord.answer_text_list)
    }
    props.sendMessage(question, other_params_data, props.chatRecord).then(() => {
      props.chatManagement.open(props.chatRecord.id)
      props.chatManagement.write(props.chatRecord.id)
    })
  } else {
    props.sendMessage(question, other_params_data)
  }
}

const add_answer_text_list = (answer_text_list: Array<any>) => {
  answer_text_list.push([])
}

const openControl = (event: any) => {
  if (props.type !== 'log') {
    bus.emit('open-control', event)
  }
}

// 增强的列表处理逻辑，防止内容为 JSON 字符串时导致渲染错误
const answer_text_list = computed(() => {
  const list = props.chatRecord?.answer_text_list
  
  if (!list || !Array.isArray(list)) {
    return []
  }

  return list.map((item) => {
    if (!item) return []

    // 辅助函数：尝试提取内容
    const formatContent = (raw: any) => {
        if (typeof raw !== 'string') return '';
        // 简单判断是否是 JSON 对象字符串
        if (raw.trim().startsWith('{') && raw.trim().endsWith('}')) {
            try {
                const parsed = JSON.parse(raw);
                return parsed.content || parsed.message || raw;
            } catch(e) {
                return raw;
            }
        }
        return raw;
    }

    if (typeof item === 'string') {
      return [
        {
          content: formatContent(item),
          chat_record_id: undefined,
          child_node: undefined,
          runtime_node_id: undefined,
          reasoning_content: undefined,
        },
      ]
    } else if (Array.isArray(item)) {
      return item.map(sub => ({
          ...sub,
          content: formatContent(sub.content)
      }))
    } else {
      return [{
          ...item,
          content: formatContent(item.content)
      }]
    }
  })
})

function showSource(row: any) {
  if (props.type === 'log') {
    return true
  } else if (row.write_ed && 500 !== row.status) {
    return true
  }
  return false
}

const regenerationChart = (chat: chatType) => {
  props.sendMessage(chat.problem_text, { re_chat: true })
}
const stopChat = (chat: chatType) => {
  props.chatManagement.stop(chat.id)
}
const startChat = (chat: chatType) => {
  props.chatManagement.write(chat.id)
}

onMounted(() => {
  bus.on('chat:stop', () => {
    stopChat(props.chatRecord)
  })
})
</script>

<style lang="scss" scoped>
/* Gemini 风格回答气泡 */
.gemini-answer-bubble {
  width: 100%;
  .answer-wrapper {
    background: transparent;
    padding: 0;
    font-size: 16px;
    line-height: 1.6;
    color: #1f1f1f;
  }
}

/* 确保 Markdown 样式生效 */
:deep(.markdown-body) {
  color: #1f1f1f;
  p { margin-bottom: 1em; }
  h1, h2, h3 { margin-top: 1.5em; margin-bottom: 0.5em; font-weight: 600; }
  ul, ol { padding-left: 1.5em; margin-bottom: 1em; }
  pre { 
    background: #f4f6f8; 
    border-radius: 8px; 
    padding: 16px; 
    overflow-x: auto;
    margin: 16px 0;
  }
  blockquote {
    border-left: 4px solid #dfe1e5;
    padding-left: 16px;
    color: #5f6368;
    margin: 16px 0;
  }
}
</style>