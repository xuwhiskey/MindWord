<template>
  <div class="history-panel" :class="{ 'is-collapsed': isPcCollapse }">
    <div class="panel-header">
      <div class="app-info" v-show="!isPcCollapse">
        <div class="app-logo">
          <el-avatar
            v-if="isAppIcon(applicationDetail?.icon)"
            shape="square"
            :size="32"
            :src="applicationDetail?.icon"
            class="logo-avatar"
          />
          <LogoIcon v-else height="32px" />
        </div>
        <h4 class="app-name ellipsis" :title="applicationDetail?.name">
          {{ applicationDetail?.name || 'MindWord Agent' }}
        </h4>
      </div>

      <el-button
        type="primary"
        class="new-chat-btn"
        :class="{ 'icon-only': isPcCollapse }"
        @click="newChat"
      >
        <el-icon :size="16"><Plus /></el-icon>
        <span v-show="!isPcCollapse" class="ml-2">{{ $t('chat.createChat') }}</span>
      </el-button>
    </div>

    <div class="panel-content" v-loading="leftLoading">
      <div v-show="!isPcCollapse" class="list-label-row">
        <span class="label-text">{{ $t('chat.history') }}</span>
        
        <el-tooltip effect="dark" :content="$t('chat.clearChat')" placement="right">
          <div class="clear-btn" @click.stop="clearChat">
            <el-icon><Delete /></el-icon>
          </div>
        </el-tooltip>
      </div>

      <el-scrollbar>
        <div v-if="chatLogData && chatLogData.length > 0" class="history-list">
          <div
            v-for="item in chatLogData"
            :key="item.id"
            class="history-item"
            :class="{ 'active': currentChatId === item.id }"
            @click="handleClickList(item)"
          >
            <el-icon class="item-icon"><ChatDotRound /></el-icon>

            <span v-show="!isPcCollapse" class="item-title ellipsis" :title="item.name || item.abstract">
              {{ item.name || item.abstract || 'New Chat' }}
            </span>

            <div v-show="!isPcCollapse" class="item-actions" @click.stop>
              <el-dropdown trigger="click" :teleported="false">
                <span class="action-btn">
                  <el-icon><MoreFilled /></el-icon>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item @click="editLogTitle(item)">
                      <el-icon><EditPen /></el-icon> {{ $t('common.edit') }}
                    </el-dropdown-item>
                    <el-dropdown-item @click="deleteChatLog(item)" divided class="danger-text">
                      <el-icon><Delete /></el-icon> {{ $t('common.delete') }}
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </div>
        </div>
        
        <div v-else v-show="!isPcCollapse" class="empty-state">
          <el-empty :image-size="60" :description="$t('chat.noHistory')" />
        </div>

        <div v-if="chatLogData?.length && !isPcCollapse" class="list-footer-tip">
          <span>{{ $t('chat.only20history') }}</span>
        </div>
      </el-scrollbar>
    </div>
    
    <EditTitleDialog ref="EditTitleDialogRef" @refresh="refreshFieldTitle" />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Plus, ChatDotRound, MoreFilled, EditPen, Delete } from '@element-plus/icons-vue'
import { isAppIcon } from '@/utils/common'
// 假设你已有这个组件，如果没有请告诉我，我提供代码
import EditTitleDialog from './EditTitleDialog.vue'

const props = defineProps<{
  applicationDetail: any
  chatLogData: any[]
  leftLoading?: boolean
  currentChatId: string
  isPcCollapse?: boolean
}>()

const emit = defineEmits(['newChat', 'clickLog', 'deleteLog', 'refreshFieldTitle', 'clearChat'])

const EditTitleDialogRef = ref()

const newChat = () => {
  emit('newChat')
}

const handleClickList = (item: any) => {
  emit('clickLog', item)
}

const deleteChatLog = (row: any) => {
  emit('deleteLog', row)
}

const clearChat = () => {
  emit('clearChat')
}

function editLogTitle(row: any) {
  // 打开弹窗，传入 row 和 appId
  if (EditTitleDialogRef.value) {
    EditTitleDialogRef.value.open(row, props.applicationDetail?.id)
  }
}

function refreshFieldTitle(chatId: string, newTitle: string) {
  // 触发父组件更新逻辑 (API调用在父组件)
  emit('refreshFieldTitle', chatId, newTitle)
}
</script>

<style lang="scss" scoped>
/* 容器布局 */
.history-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 260px;
  background-color: #f9f9fa; /* 浅灰背景，视觉更柔和 */
  border-right: 1px solid #e5e7eb;
  transition: width 0.3s cubic-bezier(0.25, 0.8, 0.5, 1);

  &.is-collapsed {
    width: 64px;
    align-items: center;
    .panel-header { padding: 16px 8px; }
  }
}

/* 1. 头部样式 */
.panel-header {
  padding: 16px;
  flex-shrink: 0;

  .app-info {
    display: flex;
    align-items: center;
    margin-bottom: 16px;
    
    .logo-avatar {
      background: none;
      flex-shrink: 0;
    }

    .app-name {
      margin-left: 10px;
      font-weight: 600;
      font-size: 16px;
      color: #1f2937;
      overflow: hidden;
      white-space: nowrap;
      text-overflow: ellipsis;
    }
  }

  .new-chat-btn {
    width: 100%;
    border-radius: 8px;
    height: 40px;
    font-weight: 500;
    box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
    
    &.icon-only {
      width: 40px;
      padding: 0;
      display: flex;
      justify-content: center;
    }
  }
}

/* 2. 内容区域样式 */
.panel-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;

  .list-label-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 16px;
    margin-bottom: 4px;

    .label-text {
      font-size: 12px;
      color: #9ca3af;
      font-weight: 600;
    }

    .clear-btn {
      cursor: pointer;
      padding: 4px;
      border-radius: 4px;
      color: #9ca3af;
      transition: all 0.2s;
      
      &:hover {
        background-color: #fee2e2;
        color: #ef4444;
      }
    }
  }
}

/* 列表项样式 */
.history-list {
  padding: 0 8px;
}

.history-item {
  display: flex;
  align-items: center;
  height: 40px;
  padding: 0 10px;
  margin-bottom: 2px;
  border-radius: 8px;
  cursor: pointer;
  color: #4b5563;
  font-size: 14px;
  transition: background-color 0.2s;
  position: relative;
  user-select: none;

  .item-icon {
    margin-right: 10px;
    font-size: 16px;
    color: #9ca3af;
    flex-shrink: 0;
  }

  .item-title {
    flex: 1;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
    padding-right: 24px; /* 防止文字盖住操作按钮 */
  }

  /* 操作按钮容器，默认隐藏 */
  .item-actions {
    display: none;
    position: absolute;
    right: 8px;
    background: transparent;
    
    .action-btn {
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 2px;
      border-radius: 4px;
      color: #6b7280;
      &:hover {
        background-color: #d1d5db;
        color: #111827;
      }
    }
  }

  /* 悬停态 */
  &:hover {
    background-color: #e5e7eb;
    color: #111827;
    
    .item-actions {
      display: block;
    }
  }

  /* 激活态 (当前选中) */
  &.active {
    background-color: #ffffff;
    color: var(--el-color-primary);
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
    border: 1px solid #f3f4f6;
    font-weight: 500;

    .item-icon {
      color: var(--el-color-primary);
    }
  }
}

.empty-state {
  margin-top: 40px;
}

.list-footer-tip {
  text-align: center;
  color: #9ca3af;
  font-size: 12px;
  margin-top: 16px;
  margin-bottom: 16px;
}
/* 通用工具类 */
.danger-text {
  color: #ef4444;
}
.ellipsis {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>