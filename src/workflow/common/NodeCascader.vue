<template>
  <el-cascader
    @wheel="wheel"
    :teleported="false"
    :options="options"
    @visible-change="visibleChange"
    v-bind="$attrs"
    v-model="data"
    separator=" > "
    class="gemini-cascader"
  >
    <template #default="{ node, data }">
      <span v-if="data" class="flex align-center" @wheel="wheel">
        <component
          :is="iconComponent(data.type ? `${data.type}-icon` : 'base-node-icon')"
          class="mr-8"
          :size="18"
          :item="data.type === 'application-node' ? data : undefined"
        />
        {{ data.label }}
      </span>
    </template>
  </el-cascader>
</template>

<script setup lang="ts">
/* Script 内容保持不变 */
import { ref, onMounted, computed } from 'vue'
import { iconComponent } from '../icons/utils'
import { t } from '@/locales'
const props = defineProps<{
  nodeModel: any
  modelValue: Array<any>
  global?: boolean
}>()
const emit = defineEmits(['update:modelValue'])
const data = computed({
  set: (value) => {
    emit('update:modelValue', value)
  },
  get: () => {
    return props.modelValue
  },
})
const options = ref<Array<any>>([])

const wheel = (e: any) => {
  if (e.ctrlKey === true) {
    e.preventDefault()
    return true
  } else {
    e.stopPropagation()
    return true
  }
}

function visibleChange(bool: boolean) {
  if (bool) {
    options.value = props.global
      ? props.nodeModel.get_up_node_field_list(false, true).filter((v: any) => v.value === 'global')
      : props.nodeModel.get_up_node_field_list(false, true)
  }
}

const validate = () => {
  const incomingNodeValue = props.nodeModel.get_up_node_field_list(false, true)
  if (!data.value || data.value.length === 0) {
    return Promise.reject(t('views.applicationWorkflow.variable.ReferencingRequired'))
  }
  if (data.value.length < 2) {
    return Promise.reject(t('views.applicationWorkflow.variable.ReferencingError'))
  }
  const node_id = data.value[0]
  const node_field = data.value[1]
  const nodeParent = incomingNodeValue.find((item: any) => item.value === node_id)
  if (!nodeParent) {
    data.value = []
    return Promise.reject(t('views.applicationWorkflow.variable.NoReferencing'))
  }
  if (!nodeParent.children.some((item: any) => item.value === node_field)) {
    data.value = []
    return Promise.reject(t('views.applicationWorkflow.variable.NoReferencing'))
  }
  return Promise.resolve('')
}
defineExpose({ validate })
onMounted(() => {
  options.value = props.global
    ? props.nodeModel.get_up_node_field_list(false, true).filter((v: any) => v.value === 'global')
    : props.nodeModel.get_up_node_field_list(false, true)
})
</script>
<style scoped lang="scss">
.gemini-cascader {
  :deep(.el-input__wrapper) {
    border-radius: 8px;
    box-shadow: 0 0 0 1px #e3e5e8 inset;
    &:hover {
      box-shadow: 0 0 0 1px #1a73e8 inset;
    }
    &.is-focus {
      box-shadow: 0 0 0 2px rgba(26, 115, 232, 0.2) inset, 0 0 0 1px #1a73e8 inset;
    }
  }
}
</style>