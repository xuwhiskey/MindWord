<template>
  <div
    class="chat-mobile layout-bg chat-background"
    :class="classObj"
    :style="{
      '--el-color-primary': applicationDetail?.custom_theme?.theme_color,
      '--el-color-primary-light-9': hexToRgba(
        applicationDetail?.custom_theme?.theme_color || '#3370FF',
        0.1,
      ),
      '--el-color-primary-light-6': hexToRgba(
        applicationDetail?.custom_theme?.theme_color || '#3370FF',
        0.4,
      ),
      '--el-color-primary-light-06': hexToRgba(
        applicationDetail?.custom_theme?.theme_color || '#3370FF',
        0.04,
      ),
      backgroundImage: `url(${applicationDetail?.chat_background})`,
    }"
  >
    <div class="chat-mobile__header" :style="customStyle">
      <div class="flex-between h-full px-16">
        <div class="flex align-center overflow-hidden">
          <AppIcon
            iconName="app-mobile-open-history"
            style="font-size: 20px"
            class="mr-12 cursor flex-shrink-0"
            @click.prevent.stop="show = true"
          />
          <div class="mr-8 flex flex-shrink-0">
            <el-avatar
              v-if="isAppIcon(applicationDetail?.icon)"
              shape="square"
              :size="32"
              style="background: none"
            >
              <img :src="applicationDetail?.icon" alt="" />
            </el-avatar>
            <LogoIcon v-else height="32px" />
          </div>

          <h4 class="ellipsis font-bold" style="font-size: 16px;" :title="applicationDetail?.name">
            {{ applicationDetail?.name }}
          </h4>
        </div>
        <el-button
          text
          @click="newChat"
          class="p-0"
          :style="{ color: applicationDetail?.custom_theme?.header_font_color }"
        >
          <AppIcon iconName="app-create-chat" style="font-size: 20px"></AppIcon>
        </el-button>
      </div>
    </div>

    <div class="chat-mobile__main">
      <AiChat
        ref="AiChatRef"
        v-model:applicationDetails="applicationDetail"
        :available="applicationAvailable"
        :appId="applicationDetail?.id"
        :record="currentRecordList"
        :chatId="currentChatId"
        :type="type || 'ai-chat'"
        @refresh="refresh"
        @scroll="handleScroll"
        class="AiChat-embed"
      >
      </AiChat>
    </div>

    <ChatHistoryDrawer
      v-model:show="show"
      :application-detail="applicationDetail"
      :chat-log-data="chatLogData"
      :left-loading="left_loading"
      :currentChatId="currentChatId"
      @new-chat="newChat"
      @clickLog="clickListHandle"
      @delete-log="deleteLog"
      @refreshFieldTitle="refreshFieldTitle"
      @clear-chat="handleClearChat"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive, nextTick, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { isAppIcon } from '@/utils/common'
import { hexToRgba } from '@/utils/theme'
import useStore from '@/stores'
import { t } from '@/locales'
import ChatHistoryDrawer from './component/ChatHistoryDrawer.vue'
import * as chatAPI from '@/api/chat/chat'

const { common } = useStore()

// 状态定义
const AiChatRef = ref()
const loading = ref(false)
const left_loading = ref(false)
const chatLogData = ref<any[]>([])
const show = ref(false)
const currentRecordList = ref<any[]>([])
const currentChatId = ref('new') // 当前历史记录Id 默认为'new'

const props = defineProps<{
  application_profile: any
  applicationAvailable: boolean
  type?: string
}>()

const applicationDetail = computed({
  get: () => props.application_profile,
  set: (v) => {},
})

const paginationConfig = reactive({
  current_page: 1,
  page_size: 20,
  total: 0,
})

const customStyle = computed(() => {
  return {
    background: applicationDetail.value?.custom_theme?.theme_color || '#ffffff',
    color: applicationDetail.value?.custom_theme?.header_font_color || '#303133',
  }
})

const classObj = computed(() => {
  return {
    mobile: common.isMobile(),
  }
})

// ================= 核心业务逻辑 =================

onMounted(() => {
  if (applicationDetail.value?.id) {
    getChatLog(applicationDetail.value.id)
  }
})

/**
 * 获取会话列表
 */
function getChatLog(appId: string) {
  left_loading.value = true
  chatAPI.pageChat(1, 100, left_loading).then((res: any) => {
    // 兼容 records 字段或直接返回数组
    const list = Array.isArray(res?.data) ? res.data : (res?.data?.records || [])
    chatLogData.value = Array.isArray(list) ? list : []

    if (chatLogData.value.length > 0) {
      // 默认选中第一条
      const first = chatLogData.value[0]
      currentChatId.value = first.id
      getChatRecord()
    } else {
      // 无数据则新建
      newChat(false)
    }
  }).catch(err => {
    console.error('获取列表失败', err)
    chatLogData.value = []
    newChat(false)
  }).finally(() => {
    left_loading.value = false
  })
}

/**
 * 获取消息详情
 */
function getChatRecord() {
  if (currentChatId.value === 'new') {
    currentRecordList.value = []
    return Promise.resolve()
  }

  loading.value = true
  return chatAPI.pageChatRecord(
    currentChatId.value,
    paginationConfig.current_page,
    paginationConfig.page_size,
    loading,
  ).then((res: any) => {
    paginationConfig.total = res.data.total || 0
    const list = res.data.records || []
    
    const processedList = list.map((v: any) => ({
      ...v,
      write_ed: true,
      record_id: v.id
    }))

    if (paginationConfig.current_page === 1) {
      currentRecordList.value = processedList.sort((a: any, b: any) => a.create_time.localeCompare(b.create_time))
      nextTick(() => {
        AiChatRef.value?.setScrollBottom()
      })
    } else {
      currentRecordList.value = [...processedList, ...currentRecordList.value].sort((a: any, b: any) => a.create_time.localeCompare(b.create_time))
    }
  }).catch(() => {
    currentRecordList.value = []
  }).finally(() => {
    loading.value = false
  })
}

/**
 * 新建对话
 */
function newChat(callApi = true) {
  if (!callApi) {
    resetChatState()
    return
  }

  const params = { name: t('chat.createChat') || '新对话' }
  chatAPI.createChatSession(params, loading).then((res: any) => {
    if (res?.data?.id) {
      const newSession = res.data
      chatLogData.value.unshift({
        id: newSession.id,
        name: newSession.name,
        abstract: newSession.name, // 兼容字段
        create_time: newSession.create_time
      })
      // 切换选中
      currentChatId.value = newSession.id
      currentRecordList.value = []
      paginationConfig.current_page = 1
      show.value = false // 关闭抽屉
    }
  })
}

function resetChatState() {
  currentChatId.value = 'new'
  currentRecordList.value = []
  paginationConfig.current_page = 1
  paginationConfig.total = 0
  show.value = false
}

/**
 * 切换会话
 */
const clickListHandle = (item: any) => {
  if (item.id !== currentChatId.value) {
    currentChatId.value = item.id
    paginationConfig.current_page = 1
    currentRecordList.value = []
    
    if (item.id !== 'new') {
      getChatRecord()
    }
    show.value = false
  }
}

/**
 * 删除会话 (修复参数传递)
 */
function deleteLog(row: any) {
  ElMessageBox.confirm(
    t('chat.confirmDelete') || '确认删除？', 
    t('common.tip') || '提示', 
    {
      confirmButtonText: t('common.confirm'),
      cancelButtonText: t('common.cancel'),
      type: 'warning'
    }
  ).then(() => {
    // ⚠️ 关键修改：不要传递 left_loading 对象给 API
    chatAPI.deleteChat(row.id).then(() => {
      ElMessage.success(t('common.deleteSuccess'))
      
      // 本地移除
      const index = chatLogData.value.findIndex(i => i.id === row.id)
      if (index > -1) chatLogData.value.splice(index, 1)

      if (currentChatId.value === row.id) {
        if (chatLogData.value.length > 0) {
          const first = chatLogData.value[0]
          currentChatId.value = first.id
          getChatRecord()
        } else {
          newChat(false)
        }
      }
    })
  })
}

/**
 * 清空会话 (修复参数传递)
 */
function handleClearChat() {
  ElMessageBox.confirm(
    t('chat.confirmClear') || '确定清空所有？', 
    t('common.tip') || '提示', 
    {
      confirmButtonText: t('common.confirm'),
      cancelButtonText: t('common.cancel'),
      type: 'error'
    }
  ).then(() => {
    // ⚠️ 关键修改：不要传递 left_loading 对象给 API
    chatAPI.clearChat().then(() => {
      chatLogData.value = []
      newChat(false)
      ElMessage.success(t('common.clearSuccess'))
    })
  }).catch(() => {})
}

function refreshFieldTitle(chatId: string, newTitle: string) {
  const item = chatLogData.value.find(i => i.id === chatId)
  if (item) {
    item.name = newTitle
    item.abstract = newTitle
  }
  // API调用已在 EditTitleDialog 中完成，这里只需更新本地状态
}

function refresh(id: string) {
  if (currentChatId.value === 'new' && id) {
    currentChatId.value = id
  }
  getChatLog(applicationDetail.value.id)
}

function handleScroll(event: any) {
  if (
    currentChatId.value !== 'new' &&
    event.scrollTop === 0 &&
    paginationConfig.total > currentRecordList.value.length
  ) {
    const oldHeight = event.dialogScrollbar.offsetHeight
    paginationConfig.current_page += 1
    getChatRecord().then(() => {
      event.scrollDiv.setScrollTop(event.dialogScrollbar.offsetHeight - oldHeight)
    })
  }
}
</script>

<style lang="scss" scoped>
.chat-mobile {
  overflow: hidden;
  height: 100vh;
  display: flex;
  flex-direction: column;

  &__header {
    background: var(--app-header-bg-color);
    width: 100%;
    z-index: 100;
    height: var(--app-header-height);
    flex-shrink: 0;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
  }

  &__main {
    flex: 1;
    overflow: hidden;
    position: relative;
    /* 确保 AiChat 组件能撑满 */
    display: flex; 
    flex-direction: column;
    
    :deep(.ai-chat) {
      height: 100%;
    }
  }
}

:deep(.el-overlay) {
  background-color: rgba(0, 0, 0, 0.5);
}
</style>

<style lang="scss">
.markdown-body {
  color: #1f1f1f;
  font-size: 15px;
  line-height: 1.7; /* 增加行高，防止文字重叠 */
  width: 100%;
  
  /* 强制换行，解决“堆在一起”的关键 */
  white-space: pre-wrap; 
  word-wrap: break-word;

  /* 使得所有元素块级显示 */
  & > * {
    box-sizing: border-box;
  }

  /* 基础段落间距 */
  p { 
    margin-top: 0;
    margin-bottom: 1em; 
    white-space: pre-wrap; 
  }
  
  /* 标题样式 */
  h1, h2, h3, h4 { 
    margin-top: 24px; 
    margin-bottom: 12px; 
    font-weight: 600; 
    line-height: 1.3;
  }

  /* 列表样式 */
  ul, ol { 
    padding-left: 24px; 
    margin-bottom: 16px; 
    
    li {
      margin-bottom: 4px;
      p { margin-bottom: 4px; }
    }
  }

  /* 代码块样式 */
  pre { 
    background: #f4f6f8; 
    border-radius: 8px; 
    padding: 16px; 
    overflow-x: auto;
    margin: 16px 0;
    border: 1px solid #e0e0e0;
    font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
    white-space: pre; 
  }

  code {
    font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
    font-size: 0.9em;
  }

  /* 行内代码 */
  :not(pre) > code {
    background-color: rgba(0, 0, 0, 0.05);
    padding: 2px 6px;
    border-radius: 4px;
    color: #d93025; 
  }

  /* 引用块 */
  blockquote {
    border-left: 4px solid #dfe1e5;
    padding-left: 16px;
    color: #5f6368;
    margin: 16px 0;
    background: transparent;
  }

  /* 表格样式 */
  table {
    border-collapse: collapse;
    width: 100%;
    margin-bottom: 16px;
    display: block;
    overflow-x: auto;
    
    th, td {
      border: 1px solid #dfe2e5;
      padding: 8px 12px;
    }
    
    th {
      background-color: #f6f8fa;
      font-weight: 600;
    }
    
    tr:nth-child(2n) {
      background-color: #f8f8f8;
    }
  }
  
  /* 链接 */
  a {
    color: #1a73e8;
    text-decoration: none;
    &:hover {
      text-decoration: underline;
    }
  }
}
</style>