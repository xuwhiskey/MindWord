<template>
  <div
    ref="aiChatRef"
    class="ai-chat gemini-theme"
    :class="type"
    :style="{
      height: firsUserInput ? '100%' : undefined,
      paddingBottom: applicationDetails.disclaimer ? '20px' : 0,
    }"
  >
    <div
      v-show="showUserInputContent"
      :class="firsUserInput ? 'firstUserInput' : 'popperUserInput'"
    >
      <UserForm
        v-model:api_form_data="api_form_data"
        v-model:form_data="form_data"
        :application="applicationDetails"
        :type="type"
        :first="firsUserInput"
        @confirm="UserFormConfirm"
        @cancel="UserFormCancel"
        ref="userFormRef"
      ></UserForm>
    </div>

    <template v-if="!(isUserInput || isAPIInput) || !firsUserInput || type === 'log'">
      <el-scrollbar ref="scrollDiv" @scroll="handleScrollTop" class="gemini-scrollbar">
        <div ref="dialogScrollbar" class="ai-chat__content gemini-content-layout">
          <PrologueContent
            :type="type"
            :application="applicationDetails"
            :available="available"
            :send-message="sendMessage"
          ></PrologueContent>

          <template v-for="(item, index) in chatList" :key="index">
            <QuestionContent
              :type="type"
              :application="applicationDetails"
              :chat-record="item"
              class="gemini-msg-item"
            ></QuestionContent>
            <AnswerContent
              :application="applicationDetails"
              :loading="loading"
              v-model:chat-record="chatList[index]"
              :type="type"
              :send-message="sendMessage"
              :chat-management="ChatManagement"
              :executionIsRightPanel="props.executionIsRightPanel"
              @open-execution-detail="emit('openExecutionDetail', chatList[index])"
              @openParagraph="emit('openParagraph', chatList[index])"
              @openParagraphDocument="
                (val: any) => emit('openParagraphDocument', chatList[index], val)
              "
              class="gemini-msg-item"
            ></AnswerContent>
          </template>
          
          <TransitionContent
            v-if="transcribing"
            :text="t('chat.transcribing')"
            :type="type"
            :application="applicationDetails"
          ></TransitionContent>

          <div class="bottom-spacer"></div>
        </div>
      </el-scrollbar>

      <div class="gemini-input-container" v-if="type !== 'log'">
        <ChatInputOperate
          :app-id="appId"
          :application-details="applicationDetails"
          :is-mobile="isMobile"
          :type="type"
          :send-message="sendMessage"
          :open-chat-id="openChatId"
          :validate="validate"
          :chat-management="ChatManagement"
          v-model:chat-id="chartOpenId"
          v-model:loading="loading"
          v-model:show-user-input="showUserInput"
          class="gemini-input-bar"
        >
          <template #userInput>
            <el-button
              v-if="isUserInput || isAPIInput"
              class="user-input-button mb-8"
              @click="toggleUserInput"
              round
            >
              <el-icon :size="16" class="mr-4"><EditPen /></el-icon>
              <span class="ellipsis">
                {{ userInputTitle || $t('chat.userInput') }}
              </span>
            </el-button>
          </template>
        </ChatInputOperate>
      </div>

      <Control></Control>
    </template>
  </div>
</template>

<script setup lang="ts">
import { type Ref, ref, nextTick, computed, watch, reactive, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import applicationApi from '@/api/application/application'
import * as chatAPI from '@/api/chat/chat'
import { useRouter } from 'vue-router'
import { ChatManagement, type chatType } from '@/api/type/application'
import { randomId } from '@/utils/common'
import useStore from '@/stores'
import { debounce } from 'lodash'
import AnswerContent from '@/components/ai-chat/component/answer-content/index.vue'
import QuestionContent from '@/components/ai-chat/component/question-content/index.vue'
import TransitionContent from '@/components/ai-chat/component/transition-content/index.vue'
import ChatInputOperate from '@/components/ai-chat/component/chat-input-operate/index.vue'
import PrologueContent from '@/components/ai-chat/component/prologue-content/index.vue'
import UserForm from '@/components/ai-chat/component/user-form/index.vue'
import Control from '@/components/ai-chat/component/control/index.vue'
import { t } from '@/locales'
import bus from '@/bus'

const transcribing = ref<boolean>(false)
defineOptions({ name: 'AiChat' })
const route = useRoute()
const router = useRouter()
const {
  params: { accessToken, id },
  query: { mode },
} = route as any
const props = withDefaults(
  defineProps<{
    applicationDetails: any
    type?: 'log' | 'ai-chat' | 'debug-ai-chat'
    appId?: string
    record?: Array<chatType>
    available?: boolean
    chatId?: string
    executionIsRightPanel?: boolean
  }>(),
  {
    applicationDetails: () => ({}),
    available: true,
    type: 'ai-chat',
  },
)
const emit = defineEmits([
  'refresh',
  'scroll',
  'openExecutionDetail',
  'openParagraph',
  'openParagraphDocument',
])
const { application, common } = useStore()
const isMobile = computed(() => {
  return common.isMobile() || mode === 'embed' || mode === 'mobile'
})
const aiChatRef = ref()
const scrollDiv = ref()
const dialogScrollbar = ref()
const loading = ref(false)
const inputValue = ref<string>('')
const chartOpenId = ref<string>('')
const chatList = ref<any[]>([])
const form_data = ref<any>({})
const api_form_data = ref<any>({})
const userFormRef = ref<InstanceType<typeof UserForm>>()
const firsUserInput = ref(false)
const showUserInput = ref(false)
const initialFormData = ref({})
const initialApiFormData = ref({})

// 提取 <think> 标签中的思考内容，与主内容分离
// 统一使用 ReasoningRander 组件显示思考过程（与历史记录一致）
const extractThinkContent = (content: string): { content: string; reasoning_content: string } => {
  if (!content || content.indexOf('<think>') === -1) {
    return { content: content || '', reasoning_content: '' }
  }
  let reasoning = ''
  let mainContent = content

  // 提取已闭合的 <think>...</think> 块
  const completedThinkRegex = /<think>([\s\S]*?)<\/think>/g
  let match
  while ((match = completedThinkRegex.exec(content)) !== null) {
    reasoning += match[1]
  }
  mainContent = content.replace(/<think>[\s\S]*?<\/think>/g, '')

  // 处理未闭合的 <think> 标签（流式传输中）
  const unclosedMatch = mainContent.match(/<think>([\s\S]*)$/)
  if (unclosedMatch) {
    reasoning += unclosedMatch[1]
    mainContent = mainContent.replace(/<think>[\s\S]*$/, '')
  }

  return { content: mainContent.trim(), reasoning_content: reasoning.trim() }
}

const isUserInput = computed(
  () =>
    props.applicationDetails.work_flow?.nodes?.filter((v: any) => v.id === 'base-node')[0]
      ?.properties.user_input_field_list?.length > 0 || false,
)

const userInputTitle = computed(
  () =>
    props.applicationDetails.work_flow?.nodes?.filter((v: any) => v.id === 'base-node')[0]
      ?.properties?.user_input_config?.title || '',
)
const isAPIInput = computed(
  () =>
    props.type === 'debug-ai-chat' &&
    props.applicationDetails.work_flow?.nodes?.filter((v: any) => v.id === 'base-node')[0]
      ?.properties.api_input_field_list?.length > 0 || false,
)
const showUserInputContent = computed(() => {
  return (
    (((isUserInput.value || isAPIInput.value) && firsUserInput.value) || showUserInput.value) &&
    props.type !== 'log'
  )
})

// ... Watchers and Methods logic same as provided in prompt ...
watch(
  () => props.chatId,
  (val) => {
    if (val && val !== 'new') {
      chartOpenId.value = val
      firsUserInput.value = false
    } else {
      chartOpenId.value = ''
      if (isUserInput.value) {
        firsUserInput.value = true
      } else if (props.type == 'debug-ai-chat' && isAPIInput.value) {
        firsUserInput.value = true
      }
    }
  },
  { deep: true, immediate: true },
)

watch(
  () => props.applicationDetails,
  () => {
    chartOpenId.value = ''
  },
  { deep: true },
)

watch(
  () => props.record,
  (value) => {
    chatList.value = value ? value : []
  },
  {
    immediate: true,
  },
)

const toggleUserInput = () => {
  showUserInput.value = !showUserInput.value
  if (showUserInput.value) {
    initialFormData.value = JSON.parse(JSON.stringify(form_data.value))
    initialApiFormData.value = JSON.parse(JSON.stringify(api_form_data.value))
  }
}

function UserFormConfirm() {
  firsUserInput.value = false
  showUserInput.value = false
}
function UserFormCancel() {
  form_data.value = JSON.parse(JSON.stringify(initialFormData.value))
  api_form_data.value = JSON.parse(JSON.stringify(initialApiFormData.value))
  userFormRef.value?.render(form_data.value)
  showUserInput.value = false
}

const validate = () => {
  return userFormRef.value?.validate() || Promise.reject(false)
}

function sendMessage(val: string, other_params_data?: any, chat?: chatType): Promise<boolean> {
  // ... sendMessage logic (kept same as original) ...
  if (isUserInput.value) {
    if (userFormRef.value) {
      return userFormRef.value
        ?.validate()
        .then((ok) => {
          let userFormData = accessToken
            ? JSON.parse(localStorage.getItem(`${accessToken}userForm`) || '{}')
            : {}
          const newData = Object.keys(form_data.value).reduce((result: any, key: string) => {
            result[key] = Object.prototype.hasOwnProperty.call(userFormData, key)
              ? userFormData[key]
              : form_data.value[key]
            return result
          }, {})
          if (accessToken) {
            localStorage.setItem(`${accessToken}userForm`, JSON.stringify(newData))
          }

          showUserInput.value = false

          if (!loading.value && props.applicationDetails?.name) {
            handleDebounceClick(val, other_params_data, chat)
            return true
          }
          throw 'err: no send'
        })
        .catch((e) => {
          if (isAPIInput.value && props.type !== 'debug-ai-chat') {
            showUserInput.value = false
          } else {
            showUserInput.value = true
          }

          return false
        })
    } else {
      return Promise.reject(false)
    }
  } else {
    showUserInput.value = false
    if (!loading.value && props.applicationDetails?.name) {
      handleDebounceClick(val, other_params_data, chat)
      return Promise.resolve(true)
    }
    return Promise.reject(false)
  }
}

const handleDebounceClick = debounce((val, other_params_data?: any, chat?: chatType) => {
  chatMessage(chat, val, false, other_params_data)
}, 200)

const openChatId: () => Promise<string> = () => {
  const obj = props.applicationDetails
  
  if (!obj || !obj.id) {
    return Promise.reject(new Error('应用详情或ID不存在'))
  }
  
  if (props.type === 'debug-ai-chat') {
    const debugSessionId = `debug-${obj.id}-${Date.now()}`
    chartOpenId.value = debugSessionId
    return Promise.resolve(debugSessionId)
  }
  
  return getOpenChatAPI()(obj.id)
    .then((res) => {
      if (res && res.code === 200 && res.data && res.data.id) {
        const newId = res.data.id
        chartOpenId.value = newId
        
        if (route.params.chatId === 'new') {
           const newPath = route.path.replace('/new', '/' + newId)
           window.history.replaceState(null, '', newPath)
        }

        return newId
      } else {
        return Promise.reject(new Error('创建聊天会话失败'))
      }
    })
    .catch((error) => {
      console.error('❌ openChatId 失败:', error)
      return Promise.reject(error)
    })
}

const getChatMessageAPI = () => {
  // 统一使用 applicationApi.chat（与调试预览一致，返回 JSON）
  return applicationApi.chat
}
const getOpenChatAPI = () => {
  if (props.type === 'debug-ai-chat') {
    return applicationApi.open
  } else {
    return (a?: string, loading?: Ref<boolean>) => {
      const sessionData = {
        name: t('chat.createChat'),
      }
      return chatAPI.createChatSession(sessionData, loading)
    }
  }
}

function getSourceDetail(row: any) {
  if (row.record_id) {
    chatAPI.getChatRecord(row.chat_id, row.record_id, loading).then((res) => {
      const exclude_keys = ['answer_text', 'id', 'answer_text_list']
      Object.keys(res.data).forEach((key) => {
        if (!exclude_keys.includes(key)) {
          row[key] = res.data[key]
        }
      })
    })
  }
  return true
}

function getChartOpenId(chat?: any, problem?: string, re_chat?: boolean, other_params_data?: any) {
  return openChatId()
    .then(() => {
      chatMessage(chat, problem, re_chat, other_params_data)
    })
    .catch((error) => {
      console.error('❌ getChartOpenId 失败:', error)
      if (chat) {
        errorWrite(chat, error.message || '获取对话ID失败')
      }
      return Promise.reject(error)
    })
}

const getWrite = (chat: any, reader: any, stream: boolean) => {
  let tempResult = ''
  let accumulatedContent = ''

  const write_stream = ({ done, value }: { done: boolean; value: any }) => {
    try {
      if (done) {
        if (tempResult) {
          accumulatedContent += tempResult
          tempResult = ''
        }
        // 重要：提取思考内容，使用 ReasoningRander 组件统一显示
        const { content: finalContent, reasoning_content: finalReasoning } = extractThinkContent(accumulatedContent)
        ChatManagement.append(chat.id, finalContent, finalReasoning)
        ChatManagement.close(chat.id)
        return
      }
      const decoder = new TextDecoder('utf-8')
      let str = decoder.decode(value, { stream: true })

      tempResult += str

      if (tempResult.includes('data: ')) {
        const sseMessages = tempResult.match(/data: (.+)\n\n/g)

        if (sseMessages) {
          for (const message of sseMessages) {
            const content = message.replace(/^data: /, '').replace(/\n\n$/, '')

            if (content.trim()) {
              let handledAsMeta = false
              try {
                const json = JSON.parse(content)
                if (json && (json.type === 'metadata' || json.is_metadata)) {
                  console.log('🔍 [SSE] 收到 metadata 事件:', JSON.stringify(json).substring(0, 200))
                  if (Array.isArray(json.references)) {
                    chat.paragraph_list = json.references
                    chat.reference_count = json.reference_count ?? json.references.length
                    console.log('✅ [SSE] 已设置 paragraph_list, 数量:', json.references.length)
                  }
                  if (json.show_knowledge !== undefined) {
                    chat.show_knowledge = json.show_knowledge
                  }
                  if (Array.isArray(json.execution_details)) {
                    chat.execution_details = json.execution_details
                  }
                  if (Array.isArray(json.document_paths) && json.document_paths.length > 0) {
                    chat.document_paths = json.document_paths
                  }
                  if (json.workflow_debug) {
                    // console.log ...
                  }
                  handledAsMeta = true
                }
              } catch (e) {}

              if (!handledAsMeta) {
                let displayContent = content
                try {
                  const json = JSON.parse(content)
                  if (json && json.type === 'content' && json.content) {
                    displayContent = json.content
                  }
                } catch (e) {}
                
                accumulatedContent += displayContent
                // 实时渲染流式内容，提取思考内容使用 ReasoningRander 统一显示
                const { content: streamContent, reasoning_content: streamReasoning } = extractThinkContent(accumulatedContent)
                ChatManagement.append(chat.id, streamContent, streamReasoning)
              }
            }
          }
          tempResult = tempResult.replace(sseMessages.join(''), '')
        }
      } else {
        if (tempResult) {
          accumulatedContent += tempResult
          tempResult = ''
        }
      }

      return reader.read().then(write_stream)
    } catch (e) {
      console.error('❌ 流式处理错误:', e)
      return Promise.reject(e)
    }
  }

  const write_json = ({ done, value }: { done: boolean; value: any }) => {
    // ... write_json logic (mostly same) ...
     if (done) {
      const result_block = JSON.parse(tempResult)
      if (result_block.code === 500) {
        return Promise.reject(result_block.message)
      } else {
        let displayContent = ''
        if (result_block.data && result_block.data.message) {
           if (result_block.data.references) {
             chat.paragraph_list = result_block.data.references
             chat.reference_count = result_block.data.reference_count ?? result_block.data.references.length
           }
           if (result_block.data.show_knowledge !== undefined) {
             chat.show_knowledge = result_block.data.show_knowledge
           }
           if (result_block.data.execution_details) chat.execution_details = result_block.data.execution_details
           
           displayContent = result_block.data.message
        } else if (result_block.content) {
           displayContent = result_block.content
        } else if (result_block.message) {
           displayContent = result_block.message
        } else {
           if (result_block.references) {
             chat.paragraph_list = result_block.references
             chat.reference_count = result_block.reference_count ?? result_block.references.length
           }
           if (result_block.show_knowledge !== undefined) {
             chat.show_knowledge = result_block.show_knowledge
           }
           if (result_block.execution_details) chat.execution_details = result_block.execution_details
           
           displayContent = result_block.data?.message || result_block.message || result_block.content || JSON.stringify(result_block)
        }

        const { content: jsonContent, reasoning_content: jsonReasoning } = extractThinkContent(displayContent)
        ChatManagement.append(chat.id, jsonContent, jsonReasoning)
      }
      ChatManagement.close(chat.id)
      return
    }
    if (value) {
      const decoder = new TextDecoder('utf-8')
      tempResult += decoder.decode(value)
    }
    return reader.read().then(write_json)
  }
  return stream ? write_stream : write_json
}

const errorWrite = (chat: any, message?: string) => {
  ChatManagement.addChatRecord(chat, 50, loading)
  ChatManagement.write(chat.id)
  ChatManagement.append(chat.id, message || t('chat.tip.error500Message'))
  ChatManagement.updateStatus(chat.id, 500)
  ChatManagement.close(chat.id)
}

function chatMessage(chat?: any, problem?: string, re_chat?: boolean, other_params_data?: any) {
  loading.value = true
  if (!chat) {
    chat = reactive({
      id: randomId(),
      problem_text: problem ? problem : inputValue.value.trim(),
      answer_text: '',
      answer_text_list: [[]],
      buffer: [],
      reasoning_content: '',
      reasoning_content_buffer: [],
      write_ed: false,
      is_stop: false,
      record_id: '',
      chat_id: '',
      vote_status: '-1',
      status: undefined,
      upload_meta: {
        image_list: other_params_data && other_params_data.image_list ? other_params_data.image_list : [],
        document_list: other_params_data && other_params_data.document_list ? other_params_data.document_list : [],
        audio_list: other_params_data && other_params_data.audio_list ? other_params_data.audio_list : [],
        other_list: other_params_data && other_params_data.other_list ? other_params_data.other_list : [],
      },
    })
    chatList.value.push(chat)
    ChatManagement.addChatRecord(chat, 50, loading)
    ChatManagement.write(chat.id)
    inputValue.value = ''
    nextTick(() => {
      scrollDiv.value.setScrollTop(getMaxHeight())
    })
  }
  if (chat.run_time) {
    ChatManagement.addChatRecord(chat, 50, loading)
    ChatManagement.write(chat.id)
  }
  
  if (!chartOpenId.value) {
    getChartOpenId(chat, problem, re_chat, other_params_data).catch(() => {
      errorWrite(chat)
    })
  } else {
    // ... API call preparation ...
    let model_id = null
    if (props.applicationDetails?.type === 'WORK_FLOW' && props.applicationDetails?.work_flow?.nodes) {
      const aiChatNode = props.applicationDetails.work_flow.nodes.find((node: any) => node.type === 'ai-chat-node')
      if (aiChatNode?.properties?.node_data?.model_id) {
        model_id = aiChatNode.properties.node_data.model_id
      }
    }
    
    const knowledgeSetting = props.applicationDetails?.knowledge_setting || {}
    const obj = {
      message: chat.problem_text,
      stream: props.type === 'debug-ai-chat' ? false : true,
      re_chat: re_chat || false,
      model_id: model_id,
      similarity: knowledgeSetting.similarity,
      top_number: knowledgeSetting.top_n,
      search_mode: knowledgeSetting.search_mode,
      max_paragraph_char_number: knowledgeSetting.max_paragraph_char_number,
      ...(props.applicationDetails?.id && props.type === 'ai-chat' ? { application_id: props.applicationDetails.id } : {}),
      ...other_params_data,
      form_data: {
        ...form_data.value,
        ...api_form_data.value,
      },
    }

    const chatIdForPath = props.type === 'debug-ai-chat'
      ? (props.applicationDetails?.id || props.appId)
      : chartOpenId.value
      
    if (!chatIdForPath) {
        errorWrite(chat, '无法获取会话ID')
        return
    }

    const requestObj = props.type === 'debug-ai-chat'
      ? { ...obj, session_id: chartOpenId.value, application_id: props.applicationDetails?.id || props.appId }
      : obj

    console.log('🔍 [ChatMessage] type:', props.type, 'application_id:', requestObj.application_id, 'stream:', requestObj.stream)
    getChatMessageAPI()(chatIdForPath, requestObj)
      .then((response) => {
        // ... response handling ...
        const realChatId = response?.data?.chat_id || response?.chat_id
        if (realChatId && realChatId !== chartOpenId.value) {
            chartOpenId.value = realChatId
        }

        if (response && response.status === 460) {
          return Promise.reject(t('chat.tip.errorIdentifyMessage'))
        } else if (response && response.status === 461) {
          return Promise.reject(t('chat.tip.errorLimitMessage'))
        } else {
          nextTick(() => {
            scrollDiv.value.setScrollTop(getMaxHeight())
          })
          
          let contentType = ''
          let isStream = false
          if (response && response.headers && typeof response.headers.get === 'function') {
            contentType = response.headers.get('Content-Type') || ''
            isStream = obj.stream && !contentType.includes('application/json')
          } else if (response && response.headers && typeof response.headers === 'object') {
            contentType = response.headers['Content-Type'] || response.headers['content-type'] || ''
            isStream = obj.stream && !contentType.includes('application/json')
          } else {
            contentType = 'application/json'
            isStream = false
          }
          
          if (isStream && response && response.body && typeof response.body.getReader === 'function') {
            const reader = response.body.getReader()
            const write = getWrite(chat, reader, true)
            return reader.read().then(write)
          } else {
             // Non-stream response handling
             if (response && typeof response.text === 'function') {
              return response.text().then((text: string) => {
                try {
                  const result = JSON.parse(text)
                  if (result.code === 200 && result.data && result.data.message) {
                    // 提取知识来源引用
                    if (result.data.references && Array.isArray(result.data.references)) {
                      chat.paragraph_list = result.data.references
                      chat.reference_count = result.data.reference_count ?? result.data.references.length
                    }
                    if (result.data.execution_details) chat.execution_details = result.data.execution_details
                    const { content: rc, reasoning_content: rr } = extractThinkContent(result.data.message)
                    ChatManagement.append(chat.id, rc, rr)
                  } else {
                    ChatManagement.append(chat.id, '响应格式不正确')
                  }
                  ChatManagement.close(chat.id)
                } catch (e) {
                  ChatManagement.append(chat.id, '响应解析失败')
                  ChatManagement.close(chat.id)
                }
              })
            } else if (response && response.code === 200 && response.data) {
              const data = response.data
              const text = data.message ?? data.content
              if (data.references && Array.isArray(data.references)) {
                chat.paragraph_list = data.references
                chat.reference_count = data.reference_count ?? data.references.length
              }
              if (data.execution_details) chat.execution_details = data.execution_details
              if (text) {
                const { content: tc, reasoning_content: tr } = extractThinkContent(text)
                ChatManagement.append(chat.id, tc, tr)
              } else {
                const { content: dc, reasoning_content: dr } = extractThinkContent(JSON.stringify(data))
                ChatManagement.append(chat.id, dc, dr)
              }
              ChatManagement.close(chat.id)
            } else {
               // Fallback error handling
               const msg = response.message || response.content || JSON.stringify(response)
               const { content: mc, reasoning_content: mr } = extractThinkContent(msg)
               ChatManagement.append(chat.id, mc, mr)
               ChatManagement.close(chat.id)
            }
          }
        }
      })
      .then(() => {
        if (props.chatId === 'new' && chartOpenId.value) {
          emit('refresh', chartOpenId.value)
        }
        
        getSourceDetail(chat)
      })
      .finally(() => {
        ChatManagement.close(chat.id)
      })
      .catch((e: any) => {
        console.error('❌ 聊天消息发送失败:', e)
        errorWrite(chat, e + '')
      })
  }
}

const scrollTop = ref(0)
const scorll = ref(true)

const getMaxHeight = () => {
  return dialogScrollbar.value!.scrollHeight
}

const handleScrollTop = ($event: any) => {
  scrollTop.value = $event.scrollTop
  if (
    dialogScrollbar.value.scrollHeight - (scrollTop.value + scrollDiv.value.wrapRef.offsetHeight) <=
    40
  ) {
    scorll.value = true
  } else {
    scorll.value = false
  }
  emit('scroll', { ...$event, dialogScrollbar: dialogScrollbar.value, scrollDiv: scrollDiv.value })
}

const handleScroll = () => {
  if (props.type !== 'log' && scrollDiv.value) {
    if (scrollDiv.value.wrapRef.offsetHeight < dialogScrollbar.value.scrollHeight) {
      if (scorll.value) {
        scrollDiv.value.setScrollTop(getMaxHeight())
      }
    }
  }
}

onMounted(() => {
  if (isUserInput.value && localStorage.getItem(`${accessToken}userForm`)) {
    let userFormData = JSON.parse(localStorage.getItem(`${accessToken}userForm`) || '{}')
    form_data.value = userFormData
  }
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel()
  }

  ;(window as any).sendMessage = sendMessage
  bus.on('on:transcribing', (status: boolean) => {
    transcribing.value = status
    nextTick(() => {
      if (scorll.value) {
        scrollDiv.value.setScrollTop(getMaxHeight())
      }
    })
  })
})

onBeforeUnmount(() => {
  ;(window as any).sendMessage = null
})

function setScrollBottom() {
  scrollDiv.value.setScrollTop(getMaxHeight())
}

watch(
  chatList,
  () => {
    handleScroll()
  },
  { deep: true, immediate: true },
)

defineExpose({
  setScrollBottom,
})
</script>

<style lang="scss">
@use './index.scss';

/* --- Gemini Theme Styles Start --- */
.ai-chat.gemini-theme {
  position: relative;
  background-color: #fff; /* 极简白底 */
  height: 100%;
  display: flex;
  flex-direction: column;

  .gemini-scrollbar {
    flex: 1;
    .el-scrollbar__wrap {
      scroll-behavior: smooth;
    }
  }

  .gemini-content-layout {
    width: 100%;
    max-width: 860px; /* 居中阅读体验 */
    margin: 0 auto;
    padding: 24px;
    box-sizing: border-box;
  }

  .bottom-spacer {
    height: 140px; 
    width: 100%;
  }

  /* 悬浮输入框容器 */
  .gemini-input-container {
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    z-index: 100;
    display: flex;
    justify-content: center;
    pointer-events: none;
    padding-bottom: 24px;
    background: linear-gradient(to bottom, rgba(255,255,255,0) 0%, rgba(255,255,255,0.9) 25%, #fff 100%);
  }

  /* 胶囊输入框 */
  .gemini-input-bar {
    pointer-events: auto;
    width: 90%;
    max-width: 800px;
    background: #f0f4f9;
    border-radius: 36px;
    padding: 10px 16px;
    box-shadow: none;
    border: 1px solid transparent;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    
    &:hover {
      background: #e9eef6;
    }

    &:focus-within {
      background: #fff;
      box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
      border-color: #e0e0e0;
    }
    
    :deep(.el-textarea) {
        --el-input-focus-border-color: transparent;
        --el-input-hover-border-color: transparent;
        --el-input-border-color: transparent;
    }

    :deep(.el-textarea__inner) {
      background: transparent !important;
      box-shadow: none !important;
      border: none !important;
      resize: none;
      padding: 8px 0;
      color: #1f1f1f;
      font-size: 16px;

      &:focus {
        outline: none;
        box-shadow: none !important;
      }
    }
    
    :deep(.el-input-group__append), :deep(.el-input-group__prepend) {
      background: transparent;
      box-shadow: none;
      border: none;
    }
  }
}
/* --- Gemini Theme Styles End --- */

.firstUserInput {
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow: auto;
  background: #fff;
  z-index: 200;
  
  .user-form-container {
    width: 100%;
    max-width: 600px;
    padding: 40px;
    border-radius: 24px;
    background: #fff;
    box-shadow: 0 10px 40px rgba(0,0,0,0.08); 
  }
}

.debug-ai-chat {
  .user-form-container {
    max-width: 100%;
  }
}

.popperUserInput {
  position: absolute;
  z-index: 101;
  left: 50%;
  transform: translateX(-50%);
  bottom: 100px;
  width: 90%;
  max-width: 600px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.12);
  padding: 16px;
}

.video-stop-button {
  box-shadow: 0px 6px 24px 0px rgba(31, 35, 41, 0.08);
  &:hover {
    background: #ffffff;
  }
}

@media only screen and (max-width: 768px) {
  .ai-chat.gemini-theme {
     .gemini-content-layout {
       padding: 16px;
     }
     .gemini-input-bar {
       width: 95%;
       border-radius: 24px;
     }
  }
  .firstUserInput {
    .user-form-container {
      max-width: 100%;
      box-shadow: none;
    }
  }
}
</style>