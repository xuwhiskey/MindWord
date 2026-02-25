<template>
  <div>
    <el-drawer
      v-model="show"
      :with-header="false"
      class="chat-history-drawer"
      direction="ltr"
      :size="280"
      style="--el-drawer-padding-primary: 0"
    >
      <div class="drawer-layout flex flex-col h-full">
        <div class="history-container flex-1 overflow-hidden">
          <HistoryPanel
            :applicationDetail="applicationDetail"
            :chatLogData="chatLogData"
            :leftLoading="leftLoading"
            :currentChatId="currentChatId"
            :isPcCollapse="false"
            @newChat="newChat"
            @clickLog="handleClickList"
            @deleteLog="deleteChatLog"
            @refreshFieldTitle="refreshFieldTitle"
            @clearChat="clearChat"
          />
        </div>

        <div 
          class="user-info-area p-16 border-t" 
          :class="{ 'cursor-pointer hover-bg': canClickUser }"
          @click="toUserCenter"
        >
          <div class="flex align-center">
            <el-avatar
              :size="32"
              :src="chatUser.chatUserProfile?.avatar"
              style="background: #e0e7ff; color: var(--el-color-primary);"
            >
              <img v-if="!chatUser.chatUserProfile?.avatar" src="@/assets/icon_g_user.svg" style="width: 60%" alt="" />
            </el-avatar>
            
            <div class="ml-8 overflow-hidden">
              <div class="username ellipsis color-text-primary">
                {{ chatUser.chatUserProfile?.nick_name || 'User' }}
              </div>
            </div>
            
            <el-icon v-if="canClickUser" class="ml-auto color-secondary"><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </el-drawer>

    <UserCenterDrawer v-model:show="userCenterDrawerShow" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ArrowRight } from '@element-plus/icons-vue'
import useStore from '@/stores'
import UserCenterDrawer from './UserCenterDrawer.vue'
import HistoryPanel from '@/views/chat/component/HistoryPanel.vue'

// 使用 Vue 3.4+ defineModel，如果版本较低请改为 props + emit
const show = defineModel<boolean>('show')

const props = defineProps<{
  applicationDetail: any
  chatLogData: any[]
  leftLoading?: boolean
  currentChatId: string
}>()

const emit = defineEmits(['newChat', 'clickLog', 'deleteLog', 'refreshFieldTitle', 'clearChat'])

const { chatUser } = useStore()

// 判断用户栏是否可点击
const canClickUser = computed(() => {
  return chatUser.chat_profile?.authentication && 
         chatUser.chat_profile.authentication_type !== 'password'
})

const clearChat = () => {
  emit('clearChat')
}

const newChat = () => {
  emit('newChat')
  // 移动端点击新建后通常自动关闭侧边栏，根据需求决定是否保留
  // show.value = false 
}

const handleClickList = (item: any) => {
  emit('clickLog', item)
  // 选中后关闭抽屉
  show.value = false
}

const deleteChatLog = (row: any) => {
  emit('deleteLog', row)
}

function refreshFieldTitle(chatId: string, abstract: string) {
  emit('refreshFieldTitle', chatId, abstract)
}

const userCenterDrawerShow = ref(false)

function toUserCenter() {
  if (!canClickUser.value) return
  userCenterDrawerShow.value = true
}
</script>

<style lang="scss" scoped>
:deep(.chat-history-drawer) {
  .el-drawer__body {
    padding: 0 !important;
    background-color: #f9f9fa; /* 与 HistoryPanel 背景一致 */
  }
}

.drawer-layout {
  background-color: #f9f9fa;
}

.user-info-area {
  background-color: #ffffff;
  border-top: 1px solid #e5e7eb;
  transition: background-color 0.2s;
  
  &.hover-bg:active {
    background-color: #f3f4f6;
  }

  .username {
    font-size: 14px;
    font-weight: 500;
    max-width: 140px;
  }
}

/* 通用样式补丁 */
.ellipsis {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>