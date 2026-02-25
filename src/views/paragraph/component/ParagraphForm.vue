<template>
  <el-form
    ref="paragraphFormRef"
    :model="form"
    label-position="top"
    require-asterisk-position="right"
    :rules="rules"
    @submit.prevent
    class="gemini-form"
  >
    <el-form-item :label="$t('views.paragraph.form.content.label')" prop="content" class="gemini-form-item">
      <div class="editor-container" :class="{ 'is-edit': isEdit }">
        <MdEditor
          v-if="isEdit"
          v-model="form.content"
          :placeholder="$t('views.paragraph.form.content.placeholder')"
          :maxLength="100000"
          :preview="false"
          :toolbars="toolbars"
          style="height: 400px"
          @onUploadImg="onUploadImg"
          :footers="footers"
          class="gemini-editor"
        >
          <template #defFooters>
            <span class="text-secondary font-12" style="margin-left: -6px">/ 100000</span>
          </template>
        </MdEditor>
        <MdPreview
          v-else
          ref="editorRef"
          editorId="preview-only"
          :modelValue="form.content"
          class="gemini-preview"
        />
      </div>
    </el-form-item>
  </el-form>
</template>
<script setup lang="ts">
import { ref, reactive, onUnmounted, watch } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import imageApi from '@/api/image'
import { t } from '@/locales'
const props = defineProps({
  data: {
    type: Object,
    default: () => {}
  },
  isEdit: Boolean,
  knowledgeId: String
})

const toolbars = [
  'bold',
  'underline',
  'italic',
  '-',
  'title',
  'strikeThrough',
  'sub',
  'sup',
  'quote',
  'unorderedList',
  'orderedList',
  'task',
  '-',
  'codeRow',
  'code',
  'link',
  'image',
  'table',
  'mermaid',
  'katex',
  '-',
  'revoke',
  'next',
  '=',
  'pageFullscreen',
  'preview',
  'htmlPreview'
] as any[]

const footers = ['markdownTotal', 0, '=', 1, 'scrollSwitch']

const editorRef = ref()

const form = ref<any>({
  content: ''
})

const rules = reactive<FormRules>({
  content: [
    { required: true, message: t('views.paragraph.form.content.requiredMessage1'), trigger: 'blur' },
    { max: 100000, message: t('views.paragraph.form.content.requiredMessage2'), trigger: 'blur' }
  ]
})

const paragraphFormRef = ref<FormInstance>()

watch(
  () => props.data,
  (value) => {
    if (value && JSON.stringify(value) !== '{}') {
      form.value.content = value.content
    }
  },
  {
    immediate: true
  }
)
watch(
  () => props.isEdit,
  (value) => {
    if (!value) {
      paragraphFormRef.value?.clearValidate()
    }
  },
  {
    immediate: true
  }
)

/*
  表单校验
*/
function validate() {
  if (!paragraphFormRef.value) return
  return paragraphFormRef.value.validate((valid: any) => {
    return valid
  })
}

const onUploadImg = async (files: any, callback: any) => {
  const res = await Promise.all(
    files.map((file: any) => {
      return new Promise((rev, rej) => {
        const fd = new FormData()
        fd.append('file', file)
        fd.append('source_id', props.knowledgeId as string)
        fd.append('source_type', 'KNOWLEDGE')

        imageApi
          .postImage(fd)
          .then((res: any) => {
            rev(res)
          })
          .catch((error) => rej(error))
      })
    })
  )

  callback(res.map((item) => item.data))
}

onUnmounted(() => {
  form.value = {
    content: ''
  }
})

defineExpose({
  validate,
  form
})
</script>
<style scoped lang="scss">
.gemini-form {
  .gemini-form-item {
    margin-bottom: 24px;
    :deep(.el-form-item__label) {
      font-weight: 500;
      color: var(--app-text-color-primary);
      margin-bottom: 8px;
    }
  }

  /* 编辑器容器样式 */
  .editor-container {
    width: 100%;
    
    &.is-edit {
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid var(--el-border-color);
      transition: border-color 0.3s;
      
      &:hover {
        border-color: var(--el-text-color-secondary);
      }
      
      &:focus-within {
        border-color: var(--el-color-primary);
      }
    }

    /* MdEditor 内部覆盖 */
    .gemini-editor {
      border: none !important; /* 移除编辑器自带边框，使用容器边框 */
      
      :deep(.md-editor-toolbar-wrapper) {
        border-bottom: 1px solid var(--el-border-color-lighter);
        background-color: #f9faff;
      }
      
      :deep(.md-editor-content) {
        background-color: #fff;
      }
    }

    /* 预览模式样式 */
    .gemini-preview {
      background: transparent;
      padding: 0;
    }
  }
}
</style>