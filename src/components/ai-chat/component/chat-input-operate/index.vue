<template>
  <div class="ai-chat__operate p-16" @drop.prevent="handleDrop" @dragover.prevent>
    <div class="text-center mb-8" v-if="loading">
      <el-button class="border-primary video-stop-button" @click="stopChat">
        <app-icon iconName="app-video-stop" class="mr-8"></app-icon>
        {{ $t('chat.operation.stopChat') }}</el-button
      >
    </div>
    <div class="operate-textarea">
      <el-scrollbar max-height="136">
        <div
          class="p-8-12"
          v-loading="uploadLoading"
          v-if="
            uploadDocumentList.length ||
            uploadImageList.length ||
            uploadAudioList.length ||
            uploadVideoList.length ||
            uploadOtherList.length
          "
        >
          <el-row :gutter="10">
            <el-col
              v-for="(item, index) in uploadDocumentList"
              :key="index"
              :xs="24"
              :sm="props.type === 'debug-ai-chat' ? 24 : 12"
              :md="props.type === 'debug-ai-chat' ? 24 : 12"
              :lg="props.type === 'debug-ai-chat' ? 24 : 12"
              :xl="props.type === 'debug-ai-chat' ? 24 : 12"
              class="mb-8"
            >
              <el-card
                shadow="never"
                style="--el-card-padding: 8px; max-width: 100%"
                class="file cursor"
              >
                <div
                  class="flex-between align-center"
                  @mouseenter.stop="mouseenter(item)"
                  @mouseleave.stop="mouseleave()"
                >
                  <div class="flex align-center">
                    <img :src="getImgUrl(item && item?.name)" alt="" width="24" />
                    <div class="ml-4 ellipsis-1" :title="item && item?.name">
                      {{ item && item?.name }}
                    </div>
                  </div>
                  <div
                    @click="deleteFile(item)"
                    class="delete-icon color-secondary"
                    v-if="showDelete === item.url"
                  >
                    <el-icon style="font-size: 16px; top: 2px">
                      <CircleCloseFilled />
                    </el-icon>
                  </div>
                </div>
              </el-card>
            </el-col>
            <el-col
              v-for="(item, index) in uploadOtherList"
              :key="index"
              :xs="24"
              :sm="props.type === 'debug-ai-chat' ? 24 : 12"
              :md="props.type === 'debug-ai-chat' ? 24 : 12"
              :lg="props.type === 'debug-ai-chat' ? 24 : 12"
              :xl="props.type === 'debug-ai-chat' ? 24 : 12"
              class="mb-8"
            >
              <el-card
                shadow="never"
                style="--el-card-padding: 8px; max-width: 100%"
                class="file cursor"
              >
                <div
                  class="flex-between align-center"
                  @mouseenter.stop="mouseenter(item)"
                  @mouseleave.stop="mouseleave()"
                >
                  <div class="flex align-center">
                    <img :src="getImgUrl(item && item?.name)" alt="" width="24" />
                    <div class="ml-4 ellipsis-1" :title="item && item?.name">
                      {{ item && item?.name }}
                    </div>
                  </div>
                  <div
                    @click="deleteFile(item)"
                    class="delete-icon color-secondary"
                    v-if="showDelete === item.url"
                  >
                    <el-icon style="font-size: 16px; top: 2px">
                      <CircleCloseFilled />
                    </el-icon>
                  </div>
                </div>
              </el-card>
            </el-col>

            <el-col
              :xs="24"
              :sm="props.type === 'debug-ai-chat' ? 24 : 12"
              :md="props.type === 'debug-ai-chat' ? 24 : 12"
              :lg="props.type === 'debug-ai-chat' ? 24 : 12"
              :xl="props.type === 'debug-ai-chat' ? 24 : 12"
              class="mb-8"
              v-for="(item, index) in uploadAudioList"
              :key="index"
            >
              <el-card shadow="never" style="--el-card-padding: 8px" class="file cursor">
                <div
                  class="flex-between align-center"
                  @mouseenter.stop="mouseenter(item)"
                  @mouseleave.stop="mouseleave()"
                >
                  <div class="flex align-center">
                    <img :src="getImgUrl(item && item?.name)" alt="" width="24" />
                    <div class="ml-4 ellipsis-1" :title="item && item?.name">
                      {{ item && item?.name }}
                    </div>
                  </div>
                  <div
                    @click="deleteFile(item)"
                    class="delete-icon color-secondary"
                    v-if="showDelete === item.url"
                  >
                    <el-icon style="font-size: 16px; top: 2px">
                      <CircleCloseFilled />
                    </el-icon>
                  </div>
                </div>
              </el-card>
            </el-col>
          </el-row>
          <el-space wrap>
            <template v-for="(item, index) in uploadImageList" :key="index">
              <div
                class="file file-image cursor border border-r-6"
                @mouseenter.stop="mouseenter(item)"
                @mouseleave.stop="mouseleave()"
              >
                <div
                  @click="deleteFile(item)"
                  class="delete-icon color-secondary"
                  v-if="showDelete === item.url"
                >
                  <el-icon style="font-size: 16px; top: 2px">
                    <CircleCloseFilled />
                  </el-icon>
                </div>
                <el-image
                  v-if="item.url"
                  :src="item.url"
                  alt=""
                  fit="cover"
                  style="width: 40px; height: 40px; display: block"
                  class="border-r-6"
                />
              </div>
            </template>
          </el-space>
        </div>
      </el-scrollbar>

      <el-input
        ref="quickInputRef"
        v-model="inputValue"
        :autosize="{ minRows: 1, maxRows: isMobile ? 4 : 10 }"
        type="textarea"
        :placeholder="$t('chat.inputPlaceholder.default')"
        :maxlength="100000"
        @keydown.enter="sendChatHandle($event)"
        @paste="handlePaste"
        class="chat-operate-textarea"
      />

      <div class="operate flex-between">
        <div>
          <slot name="userInput" />
        </div>
        <div class="flex align-center">
          <span class="flex align-center ml-4">
            <el-upload
              action="#"
              multiple
              :auto-upload="false"
              :show-file-list="false"
              :accept="getAcceptList()"
              :on-change="(file: any, fileList: any) => uploadFile(file, fileList)"
              v-model:file-list="fileAllList"
              ref="upload"
            >
              <el-tooltip
                :disabled="mode === 'mobile'"
                effect="dark"
                placement="top"
                popper-class="upload-tooltip-width"
              >
                <template #content>
                  <div class="break-all pre-wrap">
                    {{ $t('chat.uploadFile.label') }}：{{ $t('chat.uploadFile.most')
                    }}{{ fileUploadSetting.maxFiles
                    }}{{ $t('chat.uploadFile.limit') }}
                    {{ fileUploadSetting.fileLimit }}MB<br />{{
                      $t('chat.uploadFile.fileType')
                    }}：{{ getAcceptList().replace(/\./g, '').replace(/,/g, '、').toUpperCase() }}
                  </div>
                </template>
                <el-button text :disabled="checkMaxFilesLimit() || loading" class="mt-4">
                  <el-icon><Paperclip /></el-icon>
                </el-button>
              </el-tooltip>
            </el-upload>
          </span>
          <el-divider direction="vertical" />
          <el-button
            text
            class="sent-button"
            :disabled="isDisabledChat || loading || uploadLoading"
            @click="sendChatHandle"
          >
            <img
              v-show="isDisabledChat || loading || uploadLoading"
              src="@/assets/icon_g_send.svg"
              alt=""
            />
            <SendIcon v-show="!isDisabledChat && !loading && !uploadLoading" />
          </el-button>
        </div>
      </div>
    </div>

    <div class="text-center" v-if="applicationDetails.disclaimer" style="margin-top: 8px">
      <el-text type="info" v-if="applicationDetails.disclaimer" style="font-size: 12px">
        <auto-tooltip :content="applicationDetails.disclaimer_value">
          {{ applicationDetails.disclaimer_value }}
        </auto-tooltip>
      </el-text>
    </div>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, onMounted, nextTick, reactive } from 'vue'
import { t } from '@/locales'
import applicationApi from '@/api/application/application'
import { MsgWarning } from '@/utils/message'
import { type chatType } from '@/api/type/application'
import { useRoute, useRouter } from 'vue-router'
import { getImgUrl } from '@/utils/common'
import bus from '@/bus'
import * as chatAPI from '@/api/chat/chat'
const router = useRouter()
const route = useRoute()
const {
  query: { mode, question },
} = route as any
const quickInputRef = ref()
const props = withDefaults(
  defineProps<{
    applicationDetails: any
    type: 'log' | 'ai-chat' | 'debug-ai-chat'
    loading: boolean
    isMobile: boolean
    appId?: string
    chatId: string
    sendMessage: (question: string, other_params_data?: any, chat?: chatType) => void
    openChatId: () => Promise<string>
    validate: () => Promise<any>
  }>(),
  {
    applicationDetails: () => ({}),
    available: true,
  },
)
const emit = defineEmits(['update:chatId', 'update:loading', 'update:showUserInput'])
const chartOpenId = ref<string>()
const chatId_context = computed({
  get: () => {
    if (chartOpenId.value) {
      return chartOpenId.value
    }
    return props.chatId
  },
  set: (v) => {
    chartOpenId.value = v
    emit('update:chatId', v)
  },
})
const localLoading = computed({
  get: () => {
    return props.loading
  },
  set: (v) => {
    emit('update:loading', v)
  },
})

const uploadLoading = ref(false)

const upload = ref()

const imageExtensions = ['JPG', 'JPEG', 'PNG', 'GIF', 'BMP']
const documentExtensions = ['PDF', 'DOCX', 'TXT', 'XLS', 'XLSX', 'MD', 'HTML', 'CSV']
const videoExtensions: any = []
const audioExtensions = ['MP3', 'WAV', 'OGG', 'AAC', 'M4A']
let otherExtensions = ref(['PPT', 'DOC'])

// Default file upload settings (always enabled)
const fileUploadSetting = computed(() => {
  if (props.applicationDetails.file_upload_setting) {
    return props.applicationDetails.file_upload_setting
  }
  return {
    maxFiles: 5,
    fileLimit: 10,
    image: true,
    document: true,
    audio: true,
    video: false,
    other: true,
    otherExtensions: ['PPT', 'DOC'],
  }
})

const getAcceptList = () => {
  const { image, document, audio, video, other } = fileUploadSetting.value
  let accepts: any = []
  if (image) {
    accepts = [...imageExtensions]
  }
  if (document) {
    accepts = [...accepts, ...documentExtensions]
  }
  if (audio) {
    accepts = [...accepts, ...audioExtensions]
  }
  if (video) {
    accepts = [...accepts, ...videoExtensions]
  }
  if (other) {
    otherExtensions.value = fileUploadSetting.value.otherExtensions || ['PPT', 'DOC']
    accepts = [...accepts, ...otherExtensions.value]
  }

  if (accepts.length === 0) {
    return `.${t('chat.uploadFile.tipMessage')}`
  }
  return accepts.map((ext: any) => '.' + ext).join(',')
}

const checkMaxFilesLimit = () => {
  return (
    fileUploadSetting.value.maxFiles <=
    uploadImageList.value.length +
      uploadDocumentList.value.length +
      uploadAudioList.value.length +
      uploadVideoList.value.length +
      uploadOtherList.value.length
  )
}

const uploadFile = async (file: any, fileList: any) => {
  const { maxFiles, fileLimit } = fileUploadSetting.value
  const file_limit_once =
    uploadImageList.value.length +
    uploadDocumentList.value.length +
    uploadAudioList.value.length +
    uploadVideoList.value.length +
    uploadOtherList.value.length
  if (file_limit_once >= maxFiles) {
    MsgWarning(t('chat.uploadFile.limitMessage1') + maxFiles + t('chat.uploadFile.limitMessage2'))
    fileList.splice(0, fileList.length)
    return
  }
  if (fileList.filter((f: any) => f.size > fileLimit * 1024 * 1024).length > 0) {
    MsgWarning(t('chat.uploadFile.sizeLimit') + fileLimit + 'MB')
    fileList.splice(0, fileList.length)
    return
  }
  const inner = reactive(file)
  fileAllList.value.push(inner)
  if (!chatId_context.value) {
    const res = await props.openChatId()
    chatId_context.value = res
  }
  const api =
    props.type === 'debug-ai-chat'
      ? applicationApi.postUploadFile(
          file.raw,
          'TEMPORARY_120_MINUTE',
          'TEMPORARY_120_MINUTE',
          uploadLoading,
        )
      : chatAPI.postUploadFile(file.raw, chatId_context.value, 'CHAT', uploadLoading)
  api.then((ok) => {
    inner.url = ok.data
    const split_path = ok.data.split('/')
    inner.file_id = split_path[split_path.length - 1]
  })
  if (!inputValue.value && uploadImageList.value.length > 0) {
    inputValue.value = t('chat.uploadFile.imageMessage')
  }
}
// 粘贴处理
const handlePaste = (event: ClipboardEvent) => {
  const clipboardData = event.clipboardData
  if (!clipboardData) return

  const files = clipboardData.files
  if (files.length === 0) return

  Array.from(files).forEach((rawFile: File) => {
    const elFile = {
      uid: Date.now(),
      name: rawFile.name,
      size: rawFile.size,
      raw: rawFile,
      status: 'ready',
      percentage: 0,
    }

    uploadFile(elFile, [elFile])
  })

  event.preventDefault()
}
// 新增拖拽处理
const handleDrop = (event: DragEvent) => {
  event.preventDefault()
  const files = event.dataTransfer?.files
  if (!files) return

  Array.from(files).forEach((rawFile) => {
    const elFile = {
      uid: Date.now(),
      name: rawFile.name,
      size: rawFile.size,
      raw: rawFile,
      status: 'ready',
      percentage: 0,
    }
    uploadFile(elFile, [elFile])
  })
}

const inputValue = ref<string>('')

const fileAllList = ref<Array<any>>([])

const fileFilter = (fileList: Array<any>, extensionList: Array<string>) => {
  return fileList.filter((f) => {
    return extensionList.includes(f.name.split('.').pop().toUpperCase())
  })
}
const uploadImageList = computed(() => fileFilter(fileAllList.value, imageExtensions))
const uploadDocumentList = computed(() => fileFilter(fileAllList.value, documentExtensions))
const uploadVideoList = computed(() => fileFilter(fileAllList.value, videoExtensions))
const uploadAudioList = computed(() => fileFilter(fileAllList.value, audioExtensions))
const uploadOtherList = computed(() =>
  fileFilter(
    fileAllList.value,
    otherExtensions.value.map((item) => item.toUpperCase()),
  ),
)

const showDelete = ref('')

const isDisabledChat = computed(
  () => !(inputValue.value.trim() && (props.appId || props.applicationDetails?.name)),
)

function autoSendMessage() {
  props
    .validate()
    .then(() => {
      // Consolidate all uploaded files into file_list for backend workflow context
      const allFiles = [
        ...uploadImageList.value,
        ...uploadDocumentList.value,
        ...uploadAudioList.value,
        ...uploadVideoList.value,
        ...uploadOtherList.value,
      ].map((f) => ({ name: f.name, url: f.url, file_id: f.file_id }))

      props.sendMessage(inputValue.value, {
        image_list: uploadImageList.value,
        document_list: uploadDocumentList.value,
        audio_list: uploadAudioList.value,
        video_list: uploadVideoList.value,
        other_list: uploadOtherList.value,
        file_list: allFiles.length > 0 ? allFiles : undefined,
      })
      inputValue.value = ''
      fileAllList.value = []
      if (upload.value) {
        upload.value.clearFiles()
      }

      if (quickInputRef.value && quickInputRef.value.textarea) {
        quickInputRef.value.textarea.style.height = '45px'
      }
    })
    .catch(() => {
      emit('update:showUserInput', true)
    })
}

function sendChatHandle(event?: any) {
  const isMobile = /Mobi|Android|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent,
  )
  if ((isMobile || mode === 'mobile') && event?.key === 'Enter') {
    return
  }
  if (!event?.ctrlKey && !event?.shiftKey && !event?.altKey && !event?.metaKey) {
    event?.preventDefault()
    if (!isDisabledChat.value && !props.loading && !event?.isComposing && !uploadLoading.value) {
      if (inputValue.value.trim()) {
        autoSendMessage()
      }
    }
  } else {
    insertNewlineAtCursor(event)
  }
}
const insertNewlineAtCursor = (event?: any) => {
  if (!quickInputRef.value || !quickInputRef.value.$el) {
    return
  }
  const textarea = quickInputRef.value.$el.querySelector(
    '.el-textarea__inner',
  ) as HTMLTextAreaElement
  if (!textarea) {
    return
  }
  const startPos = textarea.selectionStart
  const endPos = textarea.selectionEnd
  event.preventDefault()
  inputValue.value = inputValue.value.slice(0, startPos) + '\n' + inputValue.value.slice(endPos)
  nextTick(() => {
    if (textarea) {
      textarea.setSelectionRange(startPos + 1, startPos + 1)
    }
  })
}

function deleteFile(item: any) {
  fileAllList.value = fileAllList.value.filter((i) => i != item)
}

function mouseenter(row: any) {
  showDelete.value = row.url
}

function mouseleave() {
  showDelete.value = ''
}

function stopChat() {
  bus.emit('chat:stop')
}
onMounted(() => {
  bus.on('chat-input', (message: string) => {
    inputValue.value = message
  })
  if (question) {
    inputValue.value = decodeURIComponent(question.trim())
    sendChatHandle()
    setTimeout(() => {
      const route = router.currentRoute.value
      const query = { ...route.query }
      delete query.question
      const newRoute =
        Object.entries(query)?.length > 0
          ? route.path +
            '?' +
            Object.entries(query)
              .map(([key, value]) => `${key}=${value}`)
              .join('&')
          : route.path

      history.pushState(null, '', '/ui' + newRoute)
    }, 100)
  }
  setTimeout(() => {
    nextTick(() => {
      if (quickInputRef.value && quickInputRef.value.textarea) {
        quickInputRef.value.resizeTextarea?.()
      }
    })
  }, 800)
})
</script>
<style lang="scss" scoped>
.ai-chat {
  &__operate {
    position: relative;
    width: 100%;
    box-sizing: border-box;
    z-index: 10;

    /* Gemini Input Style */
    :deep(.operate-textarea) {
      box-shadow: none; /* 移除内部阴影 */
      background-color: transparent;
      border: none;
      box-sizing: border-box;

      &:has(.el-textarea__inner:focus) {
        border: none; /* 移除聚焦边框 */
      }

      .el-textarea__inner {
        background: transparent !important;
        box-shadow: none !important;
        border: none !important;
        resize: none;
        padding: 12px 0; /* 调整内边距 */
        color: #1f1f1f;
        font-size: 16px;
        line-height: 1.5;
        min-height: 24px !important;

        &::placeholder {
          color: #8e918f;
        }
      }

      .operate {
        padding: 0;
        margin-top: 4px;

        .el-button.is-text {
          color: #444746;
          &:hover { color: #1f1f1f; background: rgba(0,0,0,0.05); }
        }

        .sent-button {
          margin-left: 8px;
          .el-icon { font-size: 24px; color: #0b57d0; } /* Google Blue */
          &:disabled .el-icon { color: #e3e3e3; }
        }

        .el-loading-spinner {
          margin-top: -15px;
          .circular {
            width: 31px;
            height: 31px;
          }
        }
      }
    }

    .file-image {
      position: relative;
      overflow: inherit;

      .delete-icon {
        position: absolute;
        right: -5px;
        top: -5px;
        z-index: 1;
      }
    }

    .upload-tooltip-width {
      width: 300px;
    }
  }
}

@media only screen and (max-width: 768px) {
  .ai-chat {
    &__operate {
      position: fixed;
      bottom: 0;
      font-size: 1rem;
      .el-icon {
        font-size: 1.4rem !important;
      }
    }
  }
}
.popperUserInput {
  position: absolute;
  z-index: 999;
  left: 0;
  bottom: 50px;
  width: calc(100% - 50px);
  max-width: 400px;
}
</style>
