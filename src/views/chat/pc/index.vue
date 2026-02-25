<template>
  <div
    class="chat-pc gemini-layout"
    :class="classObj"
    v-loading="loading"
    :style="{
      '--theme-color': applicationDetail?.custom_theme?.theme_color || '#1a73e8',
      '--gemini-bg': '#f0f4f9',
      '--gemini-surface': '#ffffff',
      '--gemini-text-primary': '#1f1f1f',
      '--gemini-text-secondary': '#444746',
    }"
  >
    <div class="flex h-full w-full">
      <div class="chat-pc__left" :class="{ 'is-collapsed': isPcCollapse }">
        <div class="history-container">
          <HistoryPanel
            :applicationDetail="applicationDetail"
            :chatLogData="chatLogData"
            :leftLoading="left_loading"
            :currentChatId="currentChatId"
            :isPcCollapse="isPcCollapse"
            @newChat="newChat"
            @clickLog="clickListHandle"
            @deleteLog="deleteLog"
            @clearChat="handleClearChat"
            @refreshFieldTitle="refreshFieldTitle"
          />
        </div>
        
        <div class="collapse-trigger-wrapper" :class="{ 'collapsed': isPcCollapse }">
          <el-tooltip :content="isPcCollapse ? $t('common.expand') : $t('common.collapse')" placement="right">
            <div class="collapse-btn" @click="isPcCollapse = !isPcCollapse">
              <el-icon :size="16" color="#444746">
                 <component :is="isPcCollapse ? 'Expand' : 'Fold'" />
              </el-icon>
            </div>
          </el-tooltip>
        </div>

        <div class="user-info-area" v-show="!isPcCollapse">
          <el-dropdown trigger="click" class="w-full" popper-class="gemini-dropdown-popper">
            <div class="user-avatar-trigger flex align-center cursor p-12 hover-bg">
              <el-avatar
                :size="32"
                class="mr-12"
                :style="{ backgroundColor: getUserColor(user.userInfo?.username), color: '#fff', fontSize: '16px', fontWeight: '600' }"
              >
                {{ getUserInitial(user.userInfo?.username) }}
              </el-avatar>
              <div class="flex-1 flex column justify-center overflow-hidden">
                <span class="text-sm font-bold ellipsis user-name">
                  {{ user.userInfo?.username || 'User' }}
                </span>
              </div>
              <el-icon class="text-secondary"><MoreFilled /></el-icon>
            </div>

            <template #dropdown>
              <el-dropdown-menu class="gemini-dropdown">
                <el-dropdown-item @click="openResetPassword">
                  <el-icon><Lock /></el-icon> {{ $t('views.login.resetPassword') }}
                </el-dropdown-item>
                <el-dropdown-item divided @click="logout" style="color: #b3261e;">
                  <el-icon><SwitchButton /></el-icon> {{ $t('layout.logout') }}
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>

      <div
        class="chat-pc__right"
        :style="{ backgroundImage: applicationDetail?.chat_background ? `url(${applicationDetail?.chat_background})` : 'none' }"
      >
        <div class="chat-main-container">
          <div class="chat-header">
            <div class="header-content">
              <h4 class="chat-title ellipsis-1">
                {{ currentChatName }}
              </h4>

              <div class="header-actions flex align-center" v-if="currentRecordList.length">
                <span v-if="paginationConfig.total" class="msg-count mr-12">
                  {{ paginationConfig.total }} {{ $t('chat.question_count') }}
                </span>
                <el-dropdown trigger="click">
                  <el-button text circle class="action-btn">
                    <el-icon :size="20"><MoreFilled /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu class="gemini-dropdown">
                      <el-dropdown-item @click="exportMarkdown">
                        <el-icon><Document /></el-icon> {{ $t('common.export') }} Markdown
                      </el-dropdown-item>
                      <el-dropdown-item @click="exportHTML">
                        <el-icon><Monitor /></el-icon> {{ $t('common.export') }} HTML
                      </el-dropdown-item>
                      <el-dropdown-item divided @click="handleClearChat" style="color: #d93025;">
                         <el-icon><Delete /></el-icon> {{ $t('common.clear') }}
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </div>
          </div>

          <div class="chat-viewport">
            <div class="chat-content-width">
              <AiChat
                ref="AiChatRef"
                v-model:applicationDetails="applicationDetail"
                :available="applicationAvailable"
                :type="(type || 'ai-chat') as 'ai-chat' | 'log' | 'debug-ai-chat'"
                :appId="applicationDetail?.id"
                :record="currentRecordList"
                :chatId="currentChatId"
                executionIsRightPanel
                @refresh="refresh"
                @scroll="handleScroll"
                @open-execution-detail="openExecutionDetail"
                @openParagraph="openKnowledgeSource"
                @openParagraphDocument="openParagraphDocument"
              />
            </div>
          </div>
        </div>

        <transition name="slide-right">
          <div
            v-if="rightPanelSize > 0"
            class="execution-detail-panel"
            :style="`width: ${rightPanelSize}px`"
          >
            <div class="panel-header">
              <h4 class="text-base font-bold ellipsis">{{ rightPanelTitle }}</h4>
              <el-button text circle @click="closeExecutionDetail">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
            <div class="panel-content" v-loading="rightPanelLoading">
              <ParagraphSourceContent
                v-if="rightPanelType === 'knowledgeSource'"
                :detail="rightPanelDetail"
              />
              <ExecutionDetailContent
                v-if="rightPanelType === 'executionDetail'"
                :detail="executionDetail"
                :appType="applicationDetail?.type"
              />
              <ParagraphDocumentContent 
                v-if="rightPanelType === 'paragraphDocument'" 
                :detail="rightPanelDetail" 
              />
            </div>
          </div>
        </transition>
      </div>
    </div>

    <ResetPassword
      ref="resetPasswordRef"
      emitConfirm
      @confirm="handleResetPassword"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, computed, watch, reactive } from 'vue'
import { marked } from 'marked'
import { saveAs } from 'file-saver'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cloneDeep } from 'lodash'
// 引入图标
import { Expand, Fold, MoreFilled, Lock, SwitchButton, Document, Monitor, Delete, Close } from '@element-plus/icons-vue'

import * as chatAPI from '@/api/chat/chat'
import useStore from '@/stores'
import useResize from '@/layout/hooks/useResize'
import { useI18n } from 'vue-i18n'

import AiChat from '@/components/ai-chat/index.vue' 
import ResetPassword from '@/layout/layout-header/avatar/ResetPassword.vue'
import ExecutionDetailContent from '@/components/ai-chat/component/knowledge-source-component/ExecutionDetailContent.vue'
import ParagraphSourceContent from '@/components/ai-chat/component/knowledge-source-component/ParagraphSourceContent.vue'
import ParagraphDocumentContent from '@/components/ai-chat/component/knowledge-source-component/ParagraphDocumentContent.vue'
import HistoryPanel from '@/views/chat/component/HistoryPanel.vue'

useResize()

const { common, chatUser, user, login } = useStore()
const router = useRouter()
const { t } = useI18n()

// Avatar helpers - 与 Header 组件一致
const AVATAR_COLORS = [
  '#4285F4', '#DB4437', '#0F9D58', '#AB47BC',
  '#00ACC1', '#FF7043', '#5C6BC0', '#EF6C00',
]
const getUserColor = (name?: string) => {
  if (!name) return AVATAR_COLORS[0]
  let hash = 0
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash)
  }
  return AVATAR_COLORS[Math.abs(hash % AVATAR_COLORS.length)]
}
const getUserInitial = (name?: string) => {
  if (!name) return 'U'
  return name.charAt(0).toUpperCase()
}

// 状态定义
const isCollapse = ref(false)
const isPcCollapse = ref(false)
const AiChatRef = ref()
const loading = ref(false)
const left_loading = ref(false)
const chatLogData = ref<any[]>([])
const currentRecordList = ref<any[]>([])
const currentChatId = ref('new')
const currentChatName = ref(t('chat.createChat'))

const paginationConfig = reactive({
  current_page: 1,
  page_size: 20,
  total: 0,
})

const rightPanelSize = ref(0)
const rightPanelTitle = ref('')
const rightPanelType = ref('')
const rightPanelLoading = ref(false)
const executionDetail = ref<any[]>([])
const rightPanelDetail = ref<any>()

const props = defineProps<{
  application_profile: any
  applicationAvailable: boolean
  type?: string
}>()

const applicationDetail = computed({
  get: () => props.application_profile,
  set: () => {},
})

const classObj = computed(() => ({
  mobile: common.isMobile(),
  hideLeft: !isCollapse.value,
  openLeft: isCollapse.value,
}))

// ================= 核心业务逻辑 =================

onMounted(() => {
  // 确保用户信息已加载（供头像/昵称显示）
  if (!user.userInfo) {
    user.initUserInfo()
    if (!user.userInfo) {
      user.profile().catch(() => {})
    }
  }
  if (applicationDetail.value?.id) {
    getChatLog(applicationDetail.value.id)
  }
})

const isTempId = (id: string | null | undefined): boolean => {
  if (!id) return true;
  return id === 'new' || id.startsWith('debug-');
}

function getChatLog(_appId: string, refresh = false, targetId: string | null = null) {
  left_loading.value = true

  chatAPI.pageChat(1, 100, left_loading).then((res: any) => {
    const list = Array.isArray(res?.data) ? res.data : (res?.data?.records || [])
    chatLogData.value = Array.isArray(list) ? list : []

    if (refresh) {
      if (targetId && !isTempId(targetId)) {
         currentChatId.value = targetId;
         const targetItem = chatLogData.value.find(i => i.id === targetId);
         if (targetItem) {
           currentChatName.value = targetItem.name || targetItem.abstract;
         }
      } 
      else if (isTempId(currentChatId.value) && chatLogData.value.length > 0) {
        const newest = chatLogData.value[0];
        currentChatId.value = newest.id;
        currentChatName.value = newest.name || newest.abstract;
        getChatRecord(true);
      }
      if (!isTempId(currentChatId.value)) {
         getChatRecord(true);
      }
    } else {
      if (chatLogData.value.length > 0) {
        const first = chatLogData.value[0];
        currentChatId.value = first.id || 'new';
        currentChatName.value = first.name || first.abstract || t('chat.createChat');
        getChatRecord(); 
      } else {
        newChat(false);
      }
    }
  }).catch(() => {
    chatLogData.value = [];
    newChat(false);
  }).finally(() => {
    left_loading.value = false;
  })
}

function getChatRecord(isBackground = false) {
  const targetId = currentChatId.value;

  if (isTempId(targetId)) {
    currentRecordList.value = [];
    return Promise.resolve();
  }

  if (!isBackground) {
    loading.value = true
  }

  return chatAPI.pageChatRecord(
    targetId,
    paginationConfig.current_page,
    paginationConfig.page_size,
    loading
  ).then((res: any) => {
    const rawList = Array.isArray(res?.data) ? res.data : (res?.data?.records || []);
    paginationConfig.total = res.data?.total || rawList.length || 0

    const processedList = rawList.map((v: any) => {
      const question = v.content || v.problem_text || '';
      let answer = v.answer_text || v.model_response || '';

      // 确保是字符串
      if (typeof answer !== 'string') {
          if (!answer) answer = '';
          else if (typeof answer === 'object') answer = JSON.stringify(answer);
          else answer = String(answer);
      }

      // 兜底：如果主要字段为空，尝试从 list 拼凑
      if (!answer && Array.isArray(v.answer_text_list) && v.answer_text_list.length > 0) {
        answer = v.answer_text_list.map((item: any) => {
          if (typeof item === 'string') return item;
          if (typeof item === 'object' && item !== null) {
            return item.content || item.text || item.message || '';
          }
          return String(item);
        }).join('');
      }

      // 提取 <think> 标签为 reasoning_content
      let reasoning_content = ''
      if (answer && answer.includes('<think>')) {
        const thinkMatch = answer.match(/<think>([\s\S]*?)<\/think>/)
        if (thinkMatch) {
          reasoning_content = thinkMatch[1].trim()
          answer = answer.replace(/<think>[\s\S]*?<\/think>/g, '').trim()
        }
      }

      // 构建与 ChatManagement.append() 一致的 answer_text_list 结构
      const standardizedAnswerList = [
          [{
              content: answer,
              reasoning_content: reasoning_content,
              chat_record_id: v.id,
              runtime_node_id: '',
              child_node: undefined,
              real_node_id: '',
          }]
      ];

      // 知识来源引用（从后端透传）
      const refs = v.references || v.paragraph_list || []
      const refCount = v.reference_count ?? (Array.isArray(refs) ? refs.length : 0)

      return {
        id: v.id,
        chat_id: v.chat_id || targetId,
        record_id: v.id,
        content: question,
        problem_text: question,
        model_response: answer,
        answer_text: answer,
        answer_text_list: standardizedAnswerList,
        buffer: [],
        reasoning_content: reasoning_content,
        reasoning_content_buffer: [],
        write_ed: true,
        is_stop: false,
        vote_status: v.vote_status || '-1',
        status: 200,
        execution_details: v.execution_details || [],
        paragraph_list: refs,
        reference_count: refCount,
        execution_time: v.execution_time || 0,
        tokens_used: v.tokens_used || 0,
        create_time: v.create_time,
        upload_meta: v.upload_meta || {
          image_list: [],
          document_list: [],
          audio_list: [],
          other_list: [],
        },
      };
    })

    if (paginationConfig.current_page === 1) {
      currentRecordList.value = processedList.sort((a: any, b: any) =>
        (a.create_time || '').localeCompare(b.create_time || '')
      )
      nextTick(() => {
        AiChatRef.value?.setScrollBottom()
      })
    } else {
      currentRecordList.value = [...processedList, ...currentRecordList.value].sort((a: any, b: any) =>
        (a.create_time || '').localeCompare(b.create_time || '')
      )
    }
  }).catch(() => {
    if (!isBackground) {
        currentRecordList.value = []
    }
  }).finally(() => {
    if (!isBackground) {
        loading.value = false
    }
  })
}

function newChat(callApi = true) {
  resetChatState()
}

function resetChatState() {
  currentChatId.value = 'new' 
  currentChatName.value = t('chat.createChat') || 'New Chat'
  currentRecordList.value = []
  paginationConfig.current_page = 1
  paginationConfig.total = 0
  closeExecutionDetail()
}

const clickListHandle = (item: any) => {
  if (currentChatId.value === item.id) return
  currentChatId.value = item.id
  currentChatName.value = item.name || item.abstract
  currentRecordList.value = []
  paginationConfig.current_page = 1
  paginationConfig.total = 0
  closeExecutionDetail()
  if (!isTempId(item.id)) {
    getChatRecord() 
  } else {
    resetChatState()
  }
}

function refresh(id: string) {
  if (isTempId(id)) {
    getChatLog(applicationDetail.value.id, true, null);
    return;
  }
  if (id && currentChatId.value !== id) {
      currentChatId.value = id;
      if (chatLogData.value.length > 0) {
        const newItemIndex = chatLogData.value.findIndex(item => isTempId(item.id));
        if (newItemIndex !== -1) {
          chatLogData.value[newItemIndex].id = id;
        }
      }
  }
  getChatLog(applicationDetail.value.id, true, id)
}

function deleteLog(row: any) {
  ElMessageBox.confirm(
    t('chat.confirmDelete'),
    t('common.tip'), 
    { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') }
  ).then(() => {
    chatAPI.deleteChat(row.id).then(() => {
      ElMessage.success(t('common.deleteSuccess'))
      const index = chatLogData.value.findIndex(i => i.id === row.id)
      if (index > -1) chatLogData.value.splice(index, 1)
      if (currentChatId.value === row.id) {
        if (chatLogData.value.length > 0) {
          clickListHandle(chatLogData.value[0])
        } else {
          newChat(false)
        }
      }
    })
  })
}

function handleClearChat() {
  ElMessageBox.confirm(
    t('chat.confirmClear'), 
    t('common.tip'), 
    { type: 'error', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') }
  ).then(() => {
    left_loading.value = true
    chatAPI.clearChat().then(() => {
      chatLogData.value = []
      newChat(false)
      ElMessage.success(t('common.clearSuccess'))
    }).finally(() => { left_loading.value = false })
  }).catch(() => {})
}

function refreshFieldTitle(chatId: string, newTitle: string) {
  const item = chatLogData.value.find(i => i.id === chatId)
  if (item) {
    item.name = newTitle
    item.abstract = newTitle
    if (currentChatId.value === chatId) currentChatName.value = newTitle
  }
}

function handleScroll(event: any) {
  if (event.scrollTop === 0 && paginationConfig.total > currentRecordList.value.length) {
    const oldHeight = event.dialogScrollbar.offsetHeight
    paginationConfig.current_page += 1
    getChatRecord(true).then(() => {
      event.scrollDiv.setScrollTop(event.dialogScrollbar.offsetHeight - oldHeight)
    })
  }
}

// ================= 右侧面板逻辑 =================

async function openExecutionDetail(row: any) {
  rightPanelSize.value = 400
  rightPanelTitle.value = t('chat.executionDetails.title')
  rightPanelType.value = 'executionDetail'
  
  if (row.execution_details) {
    executionDetail.value = cloneDeep(row.execution_details)
  } else {
    rightPanelLoading.value = true
    try {
      const res = await chatAPI.getChatRecord(row.chat_id, row.record_id, rightPanelLoading)
      executionDetail.value = cloneDeep(res.data?.execution_details || [])
    } finally {
      rightPanelLoading.value = false
    }
  }
}

function openKnowledgeSource(row: any) {
  rightPanelTitle.value = t('chat.KnowledgeSource.title')
  rightPanelType.value = 'knowledgeSource'
  rightPanelDetail.value = row
  rightPanelSize.value = 400
}

function openParagraphDocument(detail: any, row: any) {
  rightPanelTitle.value = row.document_name
  rightPanelType.value = 'paragraphDocument'
  rightPanelSize.value = 400
  rightPanelDetail.value = row
}

function closeExecutionDetail() {
  rightPanelSize.value = 0
}

// ================= 导出功能 =================

async function exportMarkdown() {
  const content = currentRecordList.value
    .map((r: any) => `## Q: ${r.content}\n\nA: ${r.model_response}\n`)
    .join('\n---\n')
  saveAs(new Blob([content], { type: 'text/markdown;charset=utf-8' }), `${currentChatName.value}.md`)
}

async function exportHTML() {
  if (!Array.isArray(currentRecordList.value)) return

  const mdContent = currentRecordList.value
    .map((r: any) => `## Q: ${r?.content || ''}\n\nA: ${r?.model_response || ''}\n`)
    .join('\n---\n')

  // [Fix] 使用异步方式调用 marked.parse (适配 marked v4+)
  const htmlContent = await marked.parse(mdContent)
  
  // 添加基础 Markdown 样式
  const fullHtml = `
    <html>
      <head>
        <style>
          body { font-family: sans-serif; line-height: 1.6; padding: 20px; max-width: 800px; margin: 0 auto; color: #333; }
          pre { background: #f4f4f4; padding: 10px; border-radius: 5px; overflow-x: auto; }
          blockquote { border-left: 4px solid #ddd; padding-left: 10px; color: #666; }
        </style>
      </head>
      <body>${htmlContent}</body>
    </html>
  `
  
  const blob = new Blob([fullHtml], { type: 'text/html;charset=utf-8' })
  saveAs(blob, `${currentChatName.value}.html`)
}

const resetPasswordRef = ref()
const openResetPassword = () => resetPasswordRef.value?.open()
const handleResetPassword = (_param: any) => {
  router.push({ name: 'login' })
}
const logout = () => {
  ElMessageBox.confirm(
    t('chat.tip.logoutContent') || '确定要退出登录吗？',
    t('common.tip') || '提示',
    {
      confirmButtonText: t('layout.logout') || '退出登录',
      cancelButtonText: t('common.cancel') || '取消',
      type: 'warning',
    }
  ).then(() => {
    // 记录当前页面路径，登录后跳回
    const currentPath = router.currentRoute.value.fullPath
    // 清除主 JWT token
    login.logout().then(() => {
      sessionStorage.removeItem(`${chatUser.accessToken}-accessToken`)
      localStorage.removeItem(`${chatUser.accessToken}-accessToken`)
      localStorage.removeItem('userInfo')
      router.push({ name: 'login', query: { redirect: currentPath } })
    }).catch(() => {
      localStorage.removeItem('token')
      localStorage.removeItem('userInfo')
      router.push({ name: 'login', query: { redirect: currentPath } })
    })
  }).catch(() => {})
}

watch(() => common.device, () => {
  if (common.isMobile()) isPcCollapse.value = false
})
</script>

<style lang="scss" scoped>
/* Gemini Theme Variables */
.gemini-layout {
  --sidebar-bg: #f0f4f9;
  --sidebar-width: 280px;
  --sidebar-collapsed-width: 72px;
  --main-bg: #ffffff;
  --text-primary: #1f1f1f;
  --text-secondary: #444746;
  --border-radius-lg: 24px;
  --border-color: transparent;
  --hover-bg: #e1e5ea;
}

.chat-pc {
  height: 100%;
  overflow: hidden;
  background: var(--gemini-bg);
  color: var(--text-primary);
  font-family: 'Google Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;

  &__left {
    position: relative;
    z-index: 10;
    width: var(--sidebar-width);
    height: 100%;
    transition: width 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    background: var(--sidebar-bg);
    display: flex;
    flex-direction: column;

    &.is-collapsed {
      width: var(--sidebar-collapsed-width);
      
      .history-container, .user-name {
        opacity: 0;
        pointer-events: none;
      }
      .user-avatar-trigger {
        justify-content: center;
        padding: 12px 0;
        .el-avatar { margin-right: 0; }
        .el-icon { display: none; }
      }
    }

    /* Collapse Button - Floating style */
    .collapse-trigger-wrapper {
      position: absolute;
      top: 50%;
      right: 16px; /* Inside the sidebar */
      transform: translateY(-50%);
      z-index: 20;
      opacity: 0;
      transition: opacity 0.2s;

      &.collapsed {
        opacity: 1;
        left: 50%;
        right: auto;
        transform: translate(-50%, -50%);
      }

      .collapse-btn {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        background: #fff;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.12);
        cursor: pointer;
        &:hover {
          background: #f1f3f4;
        }
      }
    }

    &:hover .collapse-trigger-wrapper {
      opacity: 1;
    }

    .history-container {
      flex: 1;
      overflow-y: auto;
      opacity: 1;
      transition: opacity 0.2s;
    }

    .user-info-area {
      margin-top: auto;
      padding: 12px;
      
      .user-avatar-trigger {
        border-radius: 30px;
        transition: background 0.2s;
        &.hover-bg:hover {
          background: #e0e4e9;
        }
      }
      
      .text-secondary {
        color: var(--text-secondary);
      }
    }
  }

  &__right {
    flex: 1;
    overflow: hidden;
    position: relative;
    display: flex;
    /* Card style for the main chat area */
    background: var(--main-bg);
    margin: 12px 12px 12px 0; /* Margin from sidebar */
    border-radius: var(--border-radius-lg);
    box-shadow: 0 0 0 1px rgba(0,0,0,0.02); /* Very subtle border */

    .chat-main-container {
      flex: 1;
      display: flex;
      flex-direction: column;
      overflow: hidden;
      position: relative;
    }

    /* Header - Glassmorphism & Minimalist */
    .chat-header {
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 60px;
      z-index: 10;
      background: rgba(255, 255, 255, 0.9);
      backdrop-filter: blur(8px);
      
      .header-content {
        max-width: 900px; /* Match content width */
        margin: 0 auto;
        height: 100%;
        padding: 0 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }

      .chat-title {
        font-size: 16px;
        font-weight: 500;
        color: var(--text-primary);
        margin: 0;
      }

      .msg-count {
        font-size: 12px;
        color: var(--text-secondary);
        background: #f0f4f9;
        padding: 4px 10px;
        border-radius: 12px;
      }

      .action-btn {
        color: var(--text-secondary);
        &:hover { background: #f0f4f9; }
      }
    }

    /* Content Area */
    .chat-viewport {
      flex: 1;
      overflow: hidden; /* Scroll handled by AiChat */
      padding-top: 60px; /* Space for header */
    }

    .chat-content-width {
      height: 100%;
      max-width: 860px; /* Gemini standard reading width */
      margin: 0 auto;
      position: relative;
    }

    /* Slide-out Panel */
    .execution-detail-panel {
      position: absolute;
      right: 0;
      top: 0;
      bottom: 0;
      background: #ffffff;
      border-left: 1px solid #f0f0f0;
      box-shadow: -4px 0 16px rgba(0,0,0,0.05);
      z-index: 20;
      display: flex;
      flex-direction: column;
      
      .panel-header {
        height: 60px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 16px;
        border-bottom: 1px solid #f0f0f0;
      }
      
      .panel-content {
        flex: 1;
        overflow-y: auto;
        padding: 16px;
      }
    }
  }
}

/* Transitions */
.slide-right-enter-active,
.slide-right-leave-active {
  transition: transform 0.3s ease;
}

.slide-right-enter-from,
.slide-right-leave-to {
  transform: translateX(100%);
}

@media only screen and (max-width: 1000px) {
  .chat-pc__right {
    margin: 0;
    border-radius: 0;
  }
  .chat-header .header-content {
    padding: 0 16px;
  }
}
</style>

<style lang="scss">
/* Global Styles fix for Markdown Content 
   Put this in non-scoped style tag to affect v-html content 
*/
.markdown-body {
  color: #1f1f1f;
  line-height: 1.6;
  font-size: 16px;

  p { margin-bottom: 1em; }
  
  pre {
    background-color: #f4f6f8;
    border-radius: 12px;
    padding: 16px;
    margin: 16px 0;
    overflow-x: auto;
    font-family: 'Roboto Mono', monospace;
    font-size: 14px;
  }

  code {
    background-color: #f4f6f8;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'Roboto Mono', monospace;
    font-size: 0.9em;
  }

  blockquote {
    border-left: 4px solid #dfe1e5;
    margin: 16px 0;
    padding-left: 16px;
    color: #5f6368;
  }

  ul, ol {
    padding-left: 24px;
    margin-bottom: 16px;
  }

  h1, h2, h3, h4 {
    margin-top: 24px;
    margin-bottom: 12px;
    font-weight: 600;
  }
}

/* Gemini Dropdown Style */
.gemini-dropdown {
  border-radius: 12px !important;
  padding: 8px !important;
  border: none !important;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1) !important;
  
  .el-dropdown-menu__item {
    border-radius: 8px;
    margin: 2px 0;
    &:hover {
      background-color: #f0f4f9;
      color: #1f1f1f;
    }
  }
}
</style>