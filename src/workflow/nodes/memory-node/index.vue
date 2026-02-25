<template>
  <NodeContainer :nodeModel="nodeModel">
    <h5 class="title-decoration-1 mb-12">{{ $t('views.applicationWorkflow.nodeSetting') }}</h5>
    <el-card shadow="never" class="gemini-card">
      <el-form
        @submit.prevent
        :model="form_data"
        label-position="top"
        require-asterisk-position="right"
        label-width="auto"
        ref="formRef"
        hide-required-asterisk
      >
        <!-- AI 模型选择 -->
        <el-form-item
          prop="model_id"
          :rules="{
            required: true,
            message: $t('views.application.form.aiModel.placeholder'),
            trigger: 'change',
          }"
        >
          <template #label>
            <div class="flex-between w-full">
              <div class="form-label">
                <span>{{ $t('views.application.form.aiModel.label') }}</span>
                <span class="color-danger ml-4">*</span>
              </div>
            </div>
          </template>
          <ModelSelect
            @change="model_change"
            @wheel="wheel"
            v-model="form_data.model_id"
            :placeholder="$t('views.application.form.aiModel.placeholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'LLM'"
            class="gemini-input"
          ></ModelSelect>
        </el-form-item>

        <!-- 压缩阈值 -->
        <el-form-item class="mt-12">
          <template #label>
            <div class="form-label">
              <span>{{ $t('views.applicationWorkflow.nodes.memoryNode.threshold.label') }}</span>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.memoryNode.threshold.tooltip') }}
                </template>
                <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <el-input-number
            v-model="form_data.max_char_threshold"
            :min="1000"
            :max="50000"
            :step="1000"
            size="default"
            controls-position="right"
          />
        </el-form-item>

        <!-- 最大回溯深度 -->
        <el-form-item class="mt-12">
          <template #label>
            <div class="form-label">
              <span>{{ $t('views.applicationWorkflow.nodes.memoryNode.recallDepth.label') }}</span>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.memoryNode.recallDepth.tooltip') }}
                </template>
                <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <el-input-number
            v-model="form_data.max_recall_depth"
            :min="1"
            :max="20"
            :step="1"
            size="default"
            controls-position="right"
          />
        </el-form-item>

        <!-- 返回内容开关 -->
        <el-form-item class="mt-12" @click.prevent>
          <template #label>
            <div class="flex align-center">
              <div class="mr-4 form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.aiChatNode.returnContent.label') }}</span>
              </div>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.aiChatNode.returnContent.tooltip') }}
                </template>
                <AppIcon iconName="app-warning" class="app-warning-icon"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <el-switch size="small" v-model="form_data.is_result" />
        </el-form-item>
      </el-form>
    </el-card>
  </NodeContainer>
</template>
<script setup lang="ts">
import { set, groupBy } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import { ref, computed, onMounted } from 'vue'
import useStore from '@/stores'
import { isLastNode } from '@/workflow/common/data'

const { model } = useStore()
const props = defineProps<{ nodeModel: any }>()

const wheel = (e: any) => {
  if (e.ctrlKey === true) {
    e.preventDefault()
    return true
  } else {
    e.stopPropagation()
    return true
  }
}

const form = {
  model_id: '',
  max_char_threshold: 5000,
  max_recall_depth: 5,
  temperature: 0.3,
  max_tokens: 1024,
  is_result: false,
}

const form_data = computed({
  get: () => {
    if (props.nodeModel.properties.node_data) {
      return props.nodeModel.properties.node_data
    } else {
      set(props.nodeModel.properties, 'node_data', { ...form })
    }
    return props.nodeModel.properties.node_data
  },
  set: (value) => {
    set(props.nodeModel.properties, 'node_data', value)
  },
})

const modelOptions = ref<any>(null)

function getSelectModel() {
  model.asyncGetSelectModel({ model_type: 'LLM' }).then((res: any) => {
    modelOptions.value = groupBy(res?.data, 'provider')
  })
}

const model_change = (_model_id?: string) => {
  // 模型切换时不需要额外操作
}

const formRef = ref()
const validate = () => {
  if (!form_data.value.model_id) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: 'AI 模型必选',
    })
  }
  return Promise.resolve()
}

onMounted(() => {
  if (typeof props.nodeModel.properties.node_data?.is_result === 'undefined') {
    if (isLastNode(props.nodeModel)) {
      set(props.nodeModel.properties.node_data, 'is_result', false)
    }
  }
  if (typeof props.nodeModel.properties.node_data?.max_char_threshold === 'undefined') {
    set(props.nodeModel.properties.node_data, 'max_char_threshold', 5000)
  }
  if (typeof props.nodeModel.properties.node_data?.max_recall_depth === 'undefined') {
    set(props.nodeModel.properties.node_data, 'max_recall_depth', 5)
  }
  if (typeof props.nodeModel.properties.node_data?.temperature === 'undefined') {
    set(props.nodeModel.properties.node_data, 'temperature', 0.3)
  }
  if (typeof props.nodeModel.properties.node_data?.max_tokens === 'undefined') {
    set(props.nodeModel.properties.node_data, 'max_tokens', 1024)
  }
  set(props.nodeModel, 'validate', validate)
  getSelectModel()
})
</script>
<style lang="scss" scoped>
.gemini-card {
  border-radius: 16px;
  border: 1px solid #e3e5e8;
  --el-card-padding: 16px;
}
.form-label {
  font-weight: 500;
  color: #303133;
}
.mt-12 {
  margin-top: 12px;
}
</style>
