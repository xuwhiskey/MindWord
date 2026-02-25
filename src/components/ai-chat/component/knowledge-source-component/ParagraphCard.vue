<template>
  <CardBox
    shadow="never"
    :title="index + 1 + '.' + data.title || '-'"
    class="paragraph-source-card cursor mb-8 paragraph-source-card-height"
    :style="{ height: data?.document_name?.trim() ? '300px' : '260px' }"
    :class="data.is_active ? '' : 'disabled'"
    :showIcon="false"
  >
    <template #tag>
      <div class="color-primary">
        {{ score?.toFixed(3) || data.similarity?.toFixed(3) }}
      </div>
    </template>

    <el-scrollbar height="150">
      <MdPreview ref="editorRef" editorId="preview-only" :modelValue="content" noImgZoomIn />
    </el-scrollbar>

    <template #footer>
      <el-card
        shadow="never"
        style="--el-card-padding: 8px"
        class="w-full mb-12"
        v-if="data?.document_name?.trim()"
      >
        <el-text class="flex align-center item">
          <img :src="getImgUrl(data?.document_name?.trim())" alt="" width="20" class="mr-4" />
          <div class="ml-8">
            <div class="ml-4" v-if="data?.meta?.source_file_id || data?.meta?.source_url">
              <a
                :href="getFileUrl(data?.meta?.source_file_id) || data?.meta?.source_url"
                target="_blank"
                class="ellipsis-1"
                :title="data?.document_name?.trim()"
              >
                <span :title="data?.document_name?.trim()">{{ data?.document_name }}</span>
              </a>
            </div>
            <div v-else @click="downloadSourceFile">
              <span class="ellipsis-1 break-all" :title="data?.document_name?.trim()">
                {{ data?.document_name?.trim() }}
              </span>
            </div>
          </div>
        </el-text>
      </el-card>
      <div class="flex align-center border-t" style="padding: 12px 0 8px">
        <KnowledgeIcon :type="data?.knowledge_type" :size="18" class="mr-8" />
        <span class="ellipsis-1 break-all" :title="data?.knowledge_name">
          {{ data?.knowledge_name || '-' }}
        </span>
      </div>
    </template>
  </CardBox>
</template>
<script setup lang="ts">
import { getImgUrl, getFileUrl } from '@/utils/common'
import { computed } from 'vue'
import { MsgInfo } from '@/utils/message'
import { t } from '@/locales'
import { getDownloadSourceFile } from '@/api/knowledge/document'
import useStore from '@/stores'
const props = defineProps({
  data: {
    type: Object,
    default: () => {},
  },
  content: {
    type: String,
    default: '',
  },
  index: {
    type: Number,
    default: 0,
  },
  score: {
    type: Number,
    default: null,
  },
})
const isMetaObject = computed(() => typeof props.data.meta === 'object')
const parsedMeta = computed(() => {
  try {
    return JSON.parse(props.data.meta)
  } catch (e) {
    return {}
  }
})

const meta = computed(() => (isMetaObject.value ? props.data.meta : parsedMeta.value))
function infoMessage() {
  MsgInfo(t('chat.noDocument'))
}

async function downloadSourceFile() {
  // 兼容不同字段命名（snake/camel/meta）
  const documentName = (props.data?.document_name || props.data?.documentName || '').trim()
  const knowledgeId =
    props.data?.knowledge_id ||
    props.data?.knowledgeId ||
    (meta.value as any)?.knowledge_id ||
    (meta.value as any)?.knowledgeId
  const documentId =
    props.data?.document_id ||
    props.data?.documentId ||
    (meta.value as any)?.document_id ||
    (meta.value as any)?.documentId

  // 便于排查：确认点击是否触发以及数据是否带齐
  console.debug('[KnowledgeSource] downloadSourceFile click', { knowledgeId, documentId, documentName })

  if (knowledgeId && documentId && documentName) {
    try {
      await getDownloadSourceFile(knowledgeId, documentId, documentName)
      return
    } catch (e) {
      // 失败时给一个可理解的提示
      MsgInfo(t('chat.noDocument'))
      return
    }
  }

  // 没有 document_id 但有 knowledge_id + 文档名：走 find_by_name 再下载（与 index.vue 一致）
  if (knowledgeId && documentName) {
    try {
      const { user } = useStore()
      const workspaceId = user.getWorkspaceId()
      const resp = await fetch(
        `/admin/api/workspace/${workspaceId}/knowledge/${knowledgeId}/document/find_by_name?document_name=${encodeURIComponent(
          documentName,
        )}`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem('token')}`,
          },
        },
      )
      if (resp.ok) {
        const result = await resp.json()
        const foundId = result?.data?.document_id
        if (foundId) {
          await getDownloadSourceFile(knowledgeId, foundId, documentName)
          return
        }
      }
    } catch (e) {
      // ignore, fallback below
    }
  }

  // 没有可下载信息则保持原来的提示
  infoMessage()
}
</script>
<style lang="scss" scoped></style>
