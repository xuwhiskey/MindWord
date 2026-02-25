<template>
  <el-dialog
    class="gemini-dialog"
    :title="$t('chat.editTitle')"
    v-model="dialogVisible"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    append-to-body
    width="440px"
    align-center
  >
    <el-form
      ref="fieldFormRef"
      :model="form"
      @submit.prevent
    >
      <el-form-item
        prop="name"
        :rules="[{ required: true, message: $t('common.inputPlaceholder'), trigger: 'blur' }]"
      >
        <el-input
          v-model="form.name"
          maxlength="100"
          show-word-limit
          class="gemini-input"
          :placeholder="$t('chat.editTitle')"
          @blur="form.name = form.name.trim()"
          @keyup.enter="submit(fieldFormRef)"
        />
      </el-form-item>
    </el-form>
    
    <template #footer>
      <div class="dialog-footer">
        <el-button class="btn-text" @click="dialogVisible = false">
          {{ $t('common.cancel') }}
        </el-button>
        <el-button type="primary" class="btn-primary" @click="submit(fieldFormRef)" :loading="loading" round>
          {{ $t('common.save') }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import type { FormInstance } from 'element-plus'
import { ElMessage } from 'element-plus'
import * as chatAPI from '@/api/chat/chat'
import { t } from '@/locales'

const emit = defineEmits(['refresh'])
const fieldFormRef = ref<FormInstance>()
const loading = ref(false)
const chatId = ref('')
const dialogVisible = ref(false)

const form = reactive({
  name: ''
})

const open = (row: any) => {
  chatId.value = row.id
  form.name = row.name || row.abstract || ''
  dialogVisible.value = true
}

const submit = async (formEl: FormInstance | undefined) => {
  if (!formEl) return
  await formEl.validate(async (valid) => {
    if (valid) {
      try {
        loading.value = true
        await chatAPI.modifyChat(chatId.value, { name: form.name })
        ElMessage.success(t('common.editSuccess'))
        emit('refresh', chatId.value, form.name)
        dialogVisible.value = false
      } catch (error) {
        console.error('Failed to modify title', error)
      } finally {
        loading.value = false
      }
    }
  })
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
/* 覆盖 Element Plus 默认样式以匹配 Gemini 风格 */
:global(.gemini-dialog) {
  border-radius: 20px;
  overflow: hidden;
  
  .el-dialog__header {
    margin-right: 0;
    padding: 24px 24px 12px;
  }
  
  .el-dialog__body {
    padding: 10px 24px;
  }

  .el-dialog__footer {
    padding: 16px 24px 24px;
    border-top: none;
  }
}

.gemini-input {
  :deep(.el-input__wrapper) {
    border-radius: 8px;
    box-shadow: 0 0 0 1px #e0e0e0 inset;
    &:hover, &.is-focus {
      box-shadow: 0 0 0 1px var(--el-color-primary) inset;
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;

  .btn-text {
    border: none;
    color: #666;
    &:hover {
      background-color: #f5f5f5;
      color: #333;
    }
  }
}
</style>