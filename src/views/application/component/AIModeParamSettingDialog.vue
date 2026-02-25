<template>
  <el-dialog
    align-center
    :title="$t('common.paramSetting')"
    v-model="dialogVisible"
    width="550px"
    append-to-body
    destroy-on-close
    class="gemini-dialog"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <div class="dialog-body-padding">
      <DynamicsForm
        v-model="form_data"
        :model="form_data"
        label-position="top"
        require-asterisk-position="right"
        :render_data="model_form_field"
        ref="dynamicsFormRef"
        class="custom-dynamics-form gemini-form"
      >
      </DynamicsForm>
    </div>

    <template #footer>
      <div class="dialog-footer-content">
        <el-button @click.prevent="dialogVisible = false" class="gemini-btn text-btn" text>
          {{ $t('common.cancel') }}
        </el-button>
        <el-button type="primary" @click="submit" :loading="loading" class="gemini-btn primary-btn" round>
          {{ $t('common.confirm') }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import type { FormField } from '@/components/dynamics-form/type'
import modelAPi from '@/api/model/model'
import applicationApi from '@/api/application/application'
import DynamicsForm from '@/components/dynamics-form/index.vue'
import permissionMap from '@/permission'

const model_form_field = ref<Array<FormField>>([])
const emit = defineEmits(['refresh'])
const dynamicsFormRef = ref<InstanceType<typeof DynamicsForm>>()
const form_data = ref<any>({})
const dialogVisible = ref(false)
const loading = ref(false)
const getApi = (model_id: string, application_id?: string) => {
  return modelAPi.getModelParamsForm(model_id, loading)
}

const modelID = ref('')

const permissionPrecise = computed(() => {
  return permissionMap['model']['workspace']
})

const open = (model_id: string, application_id?: string, model_setting_data?: any) => {
  modelID.value = model_id
  form_data.value = {}
  const api = getApi(model_id, application_id)
  api.then((ok) => {
    // 处理后端返回的数据结构
    const responseData = ok.data
    let formFields: any[] = []
    
    if (Array.isArray(responseData)) {
      formFields = responseData
    } else if (responseData && typeof responseData === 'object' && Array.isArray((responseData as any).form)) {
      formFields = (responseData as any).form
    } else {
      formFields = []
    }
    
    model_form_field.value = formFields
    
    // 设置表单数据
    if (model_setting_data) {
      form_data.value = { ...model_setting_data }
    } else {
      // 默认值处理
      const defaultData = formFields
        .map((item: any) => {
          if (item.show_default_value === true || item.show_default_value === undefined) {
            return { [item.field]: item.default_value }
          }
          return {}
        })
        .reduce((x: any, y: any) => ({ ...x, ...y }), {})
      form_data.value = defaultData
    }
  }).catch((error) => {
    console.error('❌ 获取模型参数表单失败:', error)
    model_form_field.value = []
  })
  dialogVisible.value = true
}

const reset_default = (model_id: string, application_id?: string) => {
  const api = getApi(model_id, application_id)
  api.then((ok) => {
    const responseData = ok.data
    let formFields: any[] = []
    
    if (Array.isArray(responseData)) {
      formFields = responseData
    } else if (responseData && typeof responseData === 'object' && Array.isArray((responseData as any).form)) {
      formFields = (responseData as any).form
    } else {
      formFields = []
    }
    
    model_form_field.value = formFields
    
    const model_setting_data = formFields
      .map((item: any) => {
        if (item.show_default_value === false) {
          return { [item.field]: undefined }
        } else {
          return { [item.field]: item.default_value }
        }
      })
      .reduce((x: any, y: any) => ({ ...x, ...y }), {})

    emit('refresh', model_setting_data)
  }).catch((error) => {
    console.error('❌ 获取模型参数表单失败:', error)
    model_form_field.value = []
    emit('refresh', {})
  })
}

const submit = async () => {
  dynamicsFormRef.value?.validate().then(() => {
    emit('refresh', form_data.value)
    dialogVisible.value = false
  })
}

defineExpose({ open, reset_default })
</script>

<style lang="scss" scoped>
// Gemini Colors
$gemini-primary: #0b57d0;
$gemini-surface: #f0f4f9;
$gemini-text: #1f1f1f;
$border-radius-dialog: 28px;
$border-radius-btn: 20px;

.gemini-dialog {
  border-radius: $border-radius-dialog;
  overflow: hidden;
  box-shadow: 0 24px 48px rgba(0, 0, 0, 0.18); // 更柔和的阴影

  :deep(.el-dialog__header) {
    padding: 24px 24px 16px;
    margin: 0;
    // 移除底边框，保持干净
    .el-dialog__title {
      font-weight: 500; // Google Sans Medium vibe
      font-size: 22px;
      color: $gemini-text;
    }
    .el-dialog__headerbtn {
      top: 24px;
      right: 24px;
    }
  }

  :deep(.el-dialog__body) {
    padding: 0 !important;
  }
  
  :deep(.el-dialog__footer) {
    padding: 16px 24px 24px;
    margin: 0;
  }
}

.dialog-body-padding {
  padding: 0 24px;
  max-height: 60vh;
  overflow-y: auto;
  
  // Gemini 风格滚动条
  &::-webkit-scrollbar {
    width: 8px;
  }
  &::-webkit-scrollbar-thumb {
    background-color: #dadce0;
    border-radius: 4px;
  }
}

// 动态表单样式覆盖
.custom-dynamics-form.gemini-form {
  :deep(.el-form-item) {
    margin-bottom: 24px;
    .el-form-item__label {
      font-weight: 500;
      color: #444746; // Secondary text
      margin-bottom: 8px;
    }
    
    // 输入框 Gemini 风格 (填充式)
    .el-input__wrapper, .el-textarea__inner {
      box-shadow: none !important;
      background-color: $gemini-surface;
      border-radius: 4px 4px 0 0; // Material Design 填充式输入框圆角
      border-bottom: 1px solid #727775;
      padding: 8px 12px;
      transition: all 0.2s ease;
      
      &:hover {
        background-color: darken($gemini-surface, 2%);
      }
      &.is-focus {
        border-bottom: 2px solid $gemini-primary;
        background-color: darken($gemini-surface, 2%);
      }
    }
  }
}

.dialog-footer-content {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  
  .gemini-btn {
    font-weight: 500;
    height: 40px;
    padding: 0 24px;
    border: none;
    
    &.text-btn {
      color: $gemini-primary;
      &:hover {
        background-color: rgba($gemini-primary, 0.08);
      }
    }
    
    &.primary-btn {
      background: $gemini-primary;
      &:hover {
        box-shadow: 0 1px 3px 1px rgba(0, 0, 0, 0.15);
        opacity: 0.9;
      }
    }
  }
}
</style>