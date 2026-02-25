<template>
  <el-dialog
    :title="title"
    v-model="dialogVisible"
    width="80%"
    class="paragraph-dialog gemini-dialog" 
    destroy-on-close
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    append-to-body
    @click.stop
  >
    <div v-loading="loading">
      <el-scrollbar height="550" wrap-class="paragraph-scrollbar">
        <div class="p-32"> <div style="position: absolute; right: 20px; top: 10px; z-index:10;">
            <el-button circle text @click="isEdit = true" v-if="paragraphId && !isEdit">
              <el-icon><EditPen /></el-icon>
            </el-button>
          </div>

          <ParagraphForm
            ref="paragraphFormRef"
            :data="detail"
            :isEdit="isEdit"
            :knowledge-id="id"
          />
        </div>
      </el-scrollbar>
      <div class="text-right p-24 pt-16 border-t" v-if="paragraphId && isEdit">
        <el-button @click.prevent="cancelEdit" round> {{ $t('common.cancel') }} </el-button>
        <el-button type="primary" :disabled="loading" @click="handleDebounceClick" round>
          {{ $t('common.save') }}
        </el-button>
      </div>
    </div>
    <template #footer v-if="!paragraphId">
      <span class="dialog-footer">
        <el-button @click.prevent="dialogVisible = false" round> {{ $t('common.cancel') }} </el-button>
        <el-button :disabled="loading" type="primary" @click="handleDebounceClick" round>
          {{ $t('common.submit') }}
        </el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
// ... Script 保持完全不变
import { ref, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { cloneDeep, debounce } from 'lodash'
import ParagraphForm from '@/views/paragraph/component/ParagraphForm.vue'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'

const props = defineProps<{
  title: String
  apiType: 'systemShare' | 'workspace' | 'systemManage'
}>()

const route = useRoute()
const {
  params: { id, documentId },
} = route as any

const emit = defineEmits(['refresh'])

const paragraphFormRef = ref<any>()

const dialogVisible = ref<boolean>(false)

const loading = ref(false)
const paragraphId = ref('')
const detail = ref<any>({})
const isEdit = ref(false)
const document_id = ref('')
const dataset_id = ref('')
const cloneData = ref(null)
const position = ref(null)

watch(dialogVisible, (bool) => {
  if (!bool) {
    paragraphId.value = ''
    detail.value = {}
    isEdit.value = false
    document_id.value = ''
    dataset_id.value = ''
    cloneData.value = null
  }
})

const cancelEdit = () => {
  isEdit.value = false
  detail.value = cloneDeep(cloneData.value)
}

const open = (data: any, str: any) => {
  if (data && !str) {
    detail.value.content = data.content
    cloneData.value = cloneDeep(detail.value)
    paragraphId.value = data.id
    document_id.value = data.document_id
    dataset_id.value = data.dataset_id || id
  } else {
    isEdit.value = true
    if (str === 'add') {
      position.value = data.position
    }
  }
  dialogVisible.value = true
}
const submitHandle = async () => {
  if (await paragraphFormRef.value?.validate()) {
    loading.value = true
    if (paragraphId.value) {
      loadSharedApi({ type: 'paragraph', systemType: props.apiType })
        .putParagraph(
          dataset_id.value,
          documentId || document_id.value,
          paragraphId.value,
          paragraphFormRef.value?.form,
          loading,
        )
        .then((res: any) => {
          isEdit.value = false
          emit('refresh', res.data)
        })
    } else {
      const obj = {
        position: String(position.value) ? position.value : null,
        ...paragraphFormRef.value?.form,
      }
      loadSharedApi({ type: 'paragraph', systemType: props.apiType })
        .postParagraph(id, documentId, obj, loading)
        .then(() => {
          dialogVisible.value = false
          emit('refresh')
        })
    }
  }
}
const handleDebounceClick = debounce(() => {
  submitHandle()
}, 200)

defineExpose({ open, dialogVisible })
</script>

<style lang="scss">
/* 全局样式覆盖，用于 Dialog */
.gemini-dialog {
  border-radius: 24px; /* 大圆角 */
  overflow: hidden;
  box-shadow: 0 8px 24px rgba(0,0,0,0.16);
  
  .el-dialog__header {
    padding: 20px 24px;
    border-bottom: 1px solid var(--el-border-color-lighter);
    margin-right: 0;
  }
  
  .el-dialog__body {
    padding: 0 !important;
  }

  .el-dialog__footer {
    padding: 16px 24px;
    border-top: 1px solid var(--el-border-color-lighter);
  }
}
</style>