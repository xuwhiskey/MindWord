<template>
  <el-dialog
    :title="title"
    v-model="dialogVisible"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    :destroy-on-close="true"
    :before-close="close"
    append-to-body
    class="gemini-dialog"
    width="600px"
  >
    <DynamicsFormConstructor
      v-model="dynamicsFormData"
      label-position="top"
      require-asterisk-position="right"
      ref="dynamicsFormConstructorRef"
    ></DynamicsFormConstructor>
    <template #footer>
      <span class="dialog-footer">
        <el-button class="gemini-btn" @click.prevent="dialogVisible = false"> {{$t('common.cancel')}} </el-button>
        <el-button class="gemini-btn" type="primary" @click="submit()" :loading="loading"> {{$t('common.add')}} </el-button>
      </span>
    </template>
  </el-dialog>
</template>
<script setup lang="ts">
import { ref } from 'vue'
import DynamicsFormConstructor from '@/components/dynamics-form/constructor/index.vue'
import { t } from '@/locales'
const props = withDefaults(
  defineProps<{ title?: string; addFormField: (form_data: any) => void }>(),
  { title: t('common.param.addParam') }
)
const dialogVisible = ref<boolean>(false)
const dynamicsFormConstructorRef = ref<InstanceType<typeof DynamicsFormConstructor>>()
const emit = defineEmits(['submit'])
const dynamicsFormData = ref<any>({})
const loading = ref<boolean>(false)
const open = () => {
  dialogVisible.value = true
}
const close = () => {
  dialogVisible.value = false
  dynamicsFormData.value = {}
}
const submit = () => {
  dynamicsFormConstructorRef.value?.validate().then(() => {
    props.addFormField(dynamicsFormConstructorRef.value?.getData())
    close()
  })
}
defineExpose({ close, open })
</script>
<style lang="scss">
/* 全局覆盖 Dialog 样式以匹配 Gemini 风格 */
.gemini-dialog {
  border-radius: 24px !important;
  box-shadow: 0px 24px 48px rgba(0, 0, 0, 0.1) !important;
  
  .el-dialog__header {
    padding: 24px 24px 16px;
    margin-right: 0;
    border-bottom: 1px solid #eff1f3;
    .el-dialog__title {
      font-weight: 500;
      font-size: 18px;
    }
  }
  .el-dialog__body {
    padding: 24px;
  }
  .el-dialog__footer {
    padding: 16px 24px 24px;
    border-top: 1px solid #eff1f3;
  }
}
.gemini-btn {
  border-radius: 20px !important; /* 胶囊按钮 */
  padding: 8px 24px !important;
  font-weight: 500;
}
</style>