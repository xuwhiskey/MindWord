<template>
  <NodeContainer :nodeModel="nodeModel">
    <h5 class="title-decoration-1 mb-12">{{ $t('views.applicationWorkflow.nodeSetting') }}</h5>
    <el-card shadow="never" class="gemini-card">
      <el-form
        @submit.prevent
        :model="chat_data"
        label-position="top"
        require-asterisk-position="right"
        label-width="auto"
        ref="aiChatNodeFormRef"
        hide-required-asterisk
      >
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
              <el-button
                :disabled="!chat_data.model_id"
                type="primary"
                link
                class="setting-btn"
                @click="openAIParamSettingDialog(chat_data.model_id)"
                @refreshForm="refreshParam"
              >
                <el-icon><Setting /></el-icon>
              </el-button>
            </div>
          </template>
          <ModelSelect
            @change="model_change"
            @wheel="wheel"
            v-model="chat_data.model_id"
            :placeholder="$t('views.application.form.aiModel.placeholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'LLM'"
            class="gemini-input"
          ></ModelSelect>
        </el-form-item>

        <el-form-item>
          <template #label>
             <div class="form-label">{{ $t('views.application.form.roleSettings.label') }}</div>
          </template>
          <MdEditorMagnify
            :title="$t('views.application.form.roleSettings.label')"
            v-model="chat_data.system"
            style="height: 100px"
            @submitDialog="submitSystemDialog"
            :placeholder="$t('views.application.form.roleSettings.label')"
            class="gemini-editor"
          />
        </el-form-item>

        <el-form-item
          prop="prompt"
          :rules="{
            required: true,
            message: $t('views.application.form.prompt.requiredMessage'),
            trigger: 'blur',
          }"
        >
          <template #label>
            <div class="flex align-center">
              <div class="mr-4 form-label">
                <span>{{ $t('views.application.form.prompt.label') }}</span>
                <span class="color-danger ml-4">*</span>
              </div>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>{{ $t('views.application.form.prompt.tooltip') }} </template>
                <AppIcon iconName="app-warning" class="app-warning-icon"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <MdEditorMagnify
            @wheel="wheel"
            :title="$t('views.application.form.prompt.label')"
            v-model="chat_data.prompt"
            style="height: 150px"
            @submitDialog="submitDialog"
            class="gemini-editor"
          />
        </el-form-item>

        <el-form-item>
          <template #label>
            <div class="flex-between">
              <div class="form-label">{{ $t('views.application.form.historyRecord.label') }}</div>
              <el-select v-model="chat_data.dialogue_type" size="small" style="width: 100px" class="gemini-select-small">
                <el-option :label="$t('views.applicationWorkflow.node')" value="NODE" />
                <el-option :label="$t('views.applicationWorkflow.workflow')" value="WORKFLOW" />
              </el-select>
            </div>
          </template>
          <el-input-number
            v-model="chat_data.dialogue_number"
            :min="0"
            :value-on-clear="0"
            controls-position="right"
            class="w-full gemini-input-number"
            :step="1"
            :step-strictly="true"
          />
        </el-form-item>
      </el-form>
    </el-card>

    <AIModeParamSettingDialog ref="AIModeParamSettingDialogRef" @refresh="refreshParam" />
  </NodeContainer>
</template>
<script setup lang="ts">
import { set, groupBy } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import type { FormInstance } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import useStore from '@/stores'
import AIModeParamSettingDialog from '@/views/application/component/AIModeParamSettingDialog.vue'
import { t } from '@/locales'
import { useRoute } from 'vue-router'
const route = useRoute()
const { model } = useStore()

const wheel = (e: any) => {
  if (e.ctrlKey === true) {
    e.preventDefault()
    return true
  } else {
    e.stopPropagation()
    return true
  }
}

function submitSystemDialog(val: string) {
  set(props.nodeModel.properties.node_data, 'system', val)
}

function submitDialog(val: string) {
  set(props.nodeModel.properties.node_data, 'prompt', val)
}

const model_change = (model_id?: string) => {
  if (model_id) {
    AIModeParamSettingDialogRef.value?.reset_default(model_id, id)
  } else {
    refreshParam({})
  }
}
const {
  params: { id },
} = route as any

// @ts-ignore
const defaultPrompt = `${t('views.applicationWorkflow.nodes.aiChatNode.defaultPrompt')}：
{{${t('views.applicationWorkflow.nodes.searchKnowledgeNode.label')}.data}}
${t('views.problem.title')}：
{{${t('views.applicationWorkflow.nodes.startNode.label')}.question}}`

const form = {
  model_id: '',
  system: '',
  prompt: defaultPrompt,
  dialogue_number: 5,
  dialogue_type: 'WORKFLOW',
  temperature: null,
  max_tokens: null,
  model_setting: {},
}

const chat_data = computed({
  get: () => {
    if (props.nodeModel.properties.node_data) {
      if (!props.nodeModel.properties.node_data.model_setting) {
        set(props.nodeModel.properties.node_data, 'model_setting', {})
      }
      if (typeof props.nodeModel.properties.node_data.dialogue_number !== 'number') {
        set(props.nodeModel.properties.node_data, 'dialogue_number', form.dialogue_number)
      }
      if (!props.nodeModel.properties.node_data.dialogue_type) {
        set(props.nodeModel.properties.node_data, 'dialogue_type', form.dialogue_type)
      }
      return props.nodeModel.properties.node_data
    } else {
      set(props.nodeModel.properties, 'node_data', form)
    }
    return props.nodeModel.properties.node_data
  },
  set: (value) => {
    set(props.nodeModel.properties, 'node_data', value)
  },
})
const props = defineProps<{ nodeModel: any }>()

const aiChatNodeFormRef = ref<FormInstance>()

const modelOptions = ref<any>(null)
const AIModeParamSettingDialogRef = ref<InstanceType<typeof AIModeParamSettingDialog>>()
const validate = () => {
  return aiChatNodeFormRef.value?.validate().catch((err) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}

function getSelectModel() {
  model.asyncGetSelectModel({ model_type: 'LLM' }).then((res: any) => {
    modelOptions.value = groupBy(res?.data, 'provider')
  })
}

const openAIParamSettingDialog = (modelId: string) => {
  if (modelId) {
    AIModeParamSettingDialogRef.value?.open(modelId, id, chat_data.value.model_params_setting)
  }
}

function refreshParam(data: any) {
  set(props.nodeModel.properties.node_data, 'model_params_setting', data)
}

onMounted(() => {
  getSelectModel()
  set(props.nodeModel, 'validate', validate)
  if (!chat_data.value.dialogue_type) {
    set(props.nodeModel.properties.node_data, 'dialogue_type', 'WORKFLOW')
  }
  if (typeof chat_data.value.dialogue_number !== 'number') {
    set(props.nodeModel.properties.node_data, 'dialogue_number', form.dialogue_number)
  }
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
.setting-btn {
  border-radius: 50%;
  width: 28px;
  height: 28px;
  &:hover {
    background-color: #f1f3f4;
  }
}
.gemini-editor {
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #dcdfe6;
  &:hover {
      border-color: #c0c4cc;
  }
}
</style>