<template>
  <div class="question-content item-content mb-16 lighter">
    <div class="content p-12-16 border-r-8" :class="getClassName">
      <div class="text break-all pre-wrap">
        <div class="mb-8" v-if="document_list.length">
          <el-space wrap class="w-full media-file-width">
            <template v-for="(item, index) in document_list" :key="index">
              <el-card shadow="never" style="--el-card-padding: 8px; background: rgba(255,255,255,0.6);" class="download-file cursor">
                <div class="download-button flex align-center" @click="downloadFile(item)">
                  <el-icon class="mr-4"><Download /></el-icon>
                  {{ $t('chat.download') }}
                </div>
                <div class="show flex align-center">
                  <img :src="getImgUrl(item && item?.name)" alt="" width="24" />
                  <div class="ml-4 ellipsis-1" :title="item && item?.name">
                    {{ item && item?.name }}
                  </div>
                </div>
              </el-card>
            </template>
          </el-space>
        </div>

        <div class="mb-8" v-if="image_list.length">
          <el-space wrap>
            <template v-for="(item, index) in image_list" :key="index">
              <div class="file cursor border-r-6" v-if="item.url">
                <el-image
                  :src="item.url"
                  :zoom-rate="1.2"
                  :max-scale="7"
                  :min-scale="0.2"
                  :preview-src-list="getAttrsArray(image_list, 'url')"
                  :initial-index="index"
                  alt=""
                  fit="cover"
                  style="width: 170px; height: 170px; display: block"
                  class="border-r-6"
                />
              </div>
            </template>
          </el-space>
        </div>

        <div class="mb-8" v-if="audio_list.length">
          <el-space wrap>
            <template v-for="(item, index) in audio_list" :key="index">
              <div class="file cursor border-r-6" v-if="item.url">
                <audio
                  :src="item.url"
                  controls
                  style="width: 350px; height: 43px"
                  class="border-r-6"
                />
              </div>
            </template>
          </el-space>
        </div>

        <div class="mb-8" v-if="other_list.length">
          <el-space wrap class="w-full media-file-width">
            <template v-for="(item, index) in other_list" :key="index">
              <el-card shadow="never" style="--el-card-padding: 8px" class="download-file cursor">
                <div class="download-button flex align-center" @click="downloadFile(item)">
                  <el-icon class="mr-4"><Download /></el-icon>
                  {{ $t('chat.download') }}
                </div>
                <div class="show flex align-center">
                  <img :src="getImgUrl(item && item?.name)" alt="" width="24" />
                  <div class="ml-4 ellipsis-1" :title="item && item?.name">
                    {{ item && item?.name }}
                  </div>
                </div>
              </el-card>
            </template>
          </el-space>
        </div>

        <span class="user-text-body"> {{ chatRecord.problem_text }}</span>
      </div>
    </div>
    
    <div class="avatar-section ml-8" v-if="showAvatar">
      <div class="avatar-wrapper flex-column align-center">
        <el-avatar
          :size="28"
          :style="{ backgroundColor: getUserColor(user.userInfo?.username), color: '#fff', fontSize: '14px', fontWeight: '600' }"
        >
          {{ getUserInitial(user.userInfo?.username) }}
        </el-avatar>
        <span class="avatar-nickname">{{ nickname }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { type chatType } from '@/api/type/application'
import { getImgUrl, downloadByURL } from '@/utils/common'
import { getAttrsArray } from '@/utils/array'
import { onMounted, computed } from 'vue'
import useStore from '@/stores'
const { user } = useStore()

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

const props = defineProps<{
  application: any
  chatRecord: chatType
  type: 'log' | 'ai-chat' | 'debug-ai-chat'
}>()

const nickname = computed(() => {
  return user.userInfo?.username || props.application?.user_name || '用户'
})

const showAvatar = computed(() => {
  return props.application.show_user_avatar == undefined ? true : props.application.show_user_avatar
})

const document_list = computed(() => {
  if (props.chatRecord?.upload_meta) {
    return props.chatRecord.upload_meta?.document_list || []
  }
  const startNode = props.chatRecord.execution_details?.find(
    (detail) => detail.type === 'start-node',
  )
  return startNode?.document_list || []
})
const image_list = computed(() => {
  if (props.chatRecord?.upload_meta) {
    return props.chatRecord.upload_meta?.image_list || []
  }
  const startNode = props.chatRecord.execution_details?.find(
    (detail) => detail.type === 'start-node',
  )
  return startNode?.image_list || []
})
const audio_list = computed(() => {
  if (props.chatRecord?.upload_meta) {
    return props.chatRecord.upload_meta?.audio_list || []
  }
  const startNode = props.chatRecord.execution_details?.find(
    (detail) => detail.type === 'start-node',
  )
  return startNode?.audio_list || []
})
const other_list = computed(() => {
  if (props.chatRecord?.upload_meta) {
    return props.chatRecord.upload_meta?.other_list || []
  }
  const startNode = props.chatRecord.execution_details?.find(
    (detail) => detail.type === 'start-node',
  )
  return startNode?.other_list || []
})
const getClassName = computed(() => {
  return document_list.value.length >= 2 || other_list.value.length >= 2
    ? 'media_2'
    : document_list.value.length
      ? `media_${document_list.value.length}`
      : other_list.value.length
        ? `media_${other_list.value.length}`
        : `media_0`
})
function downloadFile(item: any) {
  downloadByURL(item.url, item.name)
}

onMounted(() => {})
</script>

<style lang="scss" scoped>
.question-content {
  display: flex;
  justify-content: flex-end;
  padding-left: var(--padding-left);
  width: 100%;
  box-sizing: border-box;

  .avatar-section {
    flex-shrink: 0;

    .avatar-wrapper {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
    }

    .avatar-nickname {
      font-size: 11px;
      color: #888;
      max-width: 48px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      text-align: center;
    }
  }

  /* Gemini Style User Bubble */
  .content {
    background: #e7f0fe; /* 浅蓝背景 */
    color: #1f1f1f;
    padding: 12px 16px;
    border-radius: 16px 16px 4px 16px; /* 调整圆角，左下角直角改为右下角小圆角 */
    max-width: 80%;
    
    .text {
      font-size: 15px;
      line-height: 1.6;
    }
    
    /* 关键样式：保留用户输入的换行符 */
    .pre-wrap {
      white-space: pre-wrap; 
      word-wrap: break-word;
    }
  }

  .download-file {
    height: 43px;

    &:hover {
      color: var(--el-color-primary);
      border: 1px solid var(--el-color-primary);

      .download-button {
        display: block;
        text-align: center;
        line-height: 26px;
      }

      .show {
        display: none;
      }
    }

    .download-button {
      display: none;
    }
  }
  .media-file-width {
    :deep(.el-space__item) {
      width: 49% !important;
    }
  }
  .media_2 {
    flex: 1;
  }
  .media_0 {
    flex: inherit;
  }
  .media_1 {
    width: 50%;
  }
}
@media only screen and (max-width: 768px) {
  .question-content {
    .content {
        max-width: 90%;
    }
    .media-file-width {
      :deep(.el-space__item) {
        min-width: 100% !important;
      }
    }
    .media_1 {
      width: 100%;
    }
  }
}
.debug-ai-chat {
  .question-content {
    .media-file-width {
      :deep(.el-space__item) {
        min-width: 100% !important;
      }
    }
    .media_1 {
      width: 100%;
    }
  }
}
</style>