<template>
  <NodeContainer :nodeModel="nodeModel">
    <el-card shadow="never" class="gemini-card">
      <el-form
        @submit.prevent
        :model="form_data"
        label-position="top"
        require-asterisk-position="right"
        label-width="auto"
        ref="rerankerNodeFormRef"
        hide-required-asterisk
      >
        <el-form-item
          prop="reranker_reference_list"
          :rules="{
            type: 'array',
            message: $t(
              'views.applicationWorkflow.nodes.rerankerNode.rerankerContent.requiredMessage',
            ),
            trigger: 'change',
            required: true,
          }"
        >
          <template #label>
            <div class="flex-between">
              <span class="form-label"
                >{{ $t('views.applicationWorkflow.nodes.rerankerNode.rerankerContent.label')
                }}<span class="color-danger ml-4">*</span></span
              >
              <el-button @click="add_reranker_reference" link type="primary">
                <el-icon class="mr-4"><Plus /></el-icon>
              </el-button>
            </div>
          </template>
          <el-row
            :gutter="8"
            style="margin-bottom: 8px"
            v-for="(reranker_reference, index) in form_data.reranker_reference_list"
            :key="index"
            class="w-full"
            align="middle"
          >
            <el-col :span="22">
              <el-form-item
                :prop="'reranker_reference_list.' + index"
                :rules="{
                  type: 'array',
                  required: true,
                  message: $t('views.applicationWorkflow.variable.placeholder'),
                  trigger: 'change',
                }"
                class="mb-0"
              >
                <NodeCascader
                  :key="index"
                  :nodeModel="nodeModel"
                  class="w-full gemini-cascader"
                  :placeholder="
                    $t(
                      'views.applicationWorkflow.nodes.rerankerNode.rerankerContent.requiredMessage',
                    )
                  "
                  v-model="form_data.reranker_reference_list[index]"
                  :teleported="true"
                />
              </el-form-item>
            </el-col>
            <el-col :span="2">
              <el-button link type="info" @click="deleteCondition(index)" class="delete-btn">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-col>
          </el-row>
        </el-form-item>
        <el-form-item>
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{
                $t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchParam')
              }}</span>
              <el-button type="primary" link @click="openParamSettingDialog" class="setting-btn">
                <el-icon><Setting /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="w-full border rounded-8 p-12" style="border-color: #dcdfe6;">
            <el-row :gutter="12">
              <el-col :span="12" class="color-secondary lighter text-xs">Score {{ $t('views.applicationWorkflow.nodes.rerankerNode.higher') }}</el-col>
              <el-col :span="12" class="lighter font-bold text-xs">{{ form_data.reranker_setting.similarity?.toFixed(3) }}</el-col>
              </el-row>
          </div>
        </el-form-item>
        <el-form-item
          prop="question_reference_address"
          :rules="{ message: $t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.requiredMessage'), trigger: 'blur', required: true }"
        >
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.label') }}<span class="color-danger ml-4">*</span></span>
            </div>
          </template>
          <NodeCascader
            ref="nodeCascaderRef"
            :nodeModel="nodeModel"
            class="w-full gemini-cascader"
            :placeholder="$t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.label')"
            v-model="form_data.question_reference_address"
            :teleported="true"
          />
        </el-form-item>
        <el-form-item
          prop="reranker_model_id"
          :rules="{ required: true, message: $t('views.applicationWorkflow.nodes.rerankerNode.reranker_model.placeholder'), trigger: 'change' }"
        >
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.rerankerNode.reranker_model.label') }}<span class="color-danger ml-4">*</span></span>
            </div>
          </template>
          <ModelSelect
            @wheel="wheel"
            v-model="form_data.reranker_model_id"
            :placeholder="$t('views.applicationWorkflow.nodes.rerankerNode.reranker_model.placeholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'RERANKER'"
            class="gemini-input"
          ></ModelSelect>
        </el-form-item>
        </el-form>
    </el-card>
    <ParamSettingDialog ref="ParamSettingDialogRef" @refresh="refreshParam" />
  </NodeContainer>
</template>
<script setup lang="ts">
import { set, cloneDeep, groupBy } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import NodeCascader from '@/workflow/common/NodeCascader.vue'
import ParamSettingDialog from './ParamSettingDialog.vue'
import { ref, computed, onMounted } from 'vue'
import applicationApi from '@/api/application/application'
import useStore from '@/stores'
import { useRoute } from 'vue-router'
const route = useRoute()
const {
  params: { id },
} = route as any
const { model } = useStore()
const props = defineProps<{ nodeModel: any }>()

const ParamSettingDialogRef = ref<InstanceType<typeof ParamSettingDialog>>()

const form = {
  reranker_reference_list: [[]],
  reranker_model_id: '',
  question_reference_address: [],
  reranker_setting: {
    top_n: 3,
    similarity: 0,
    max_paragraph_char_number: 5000,
  },
  show_knowledge: false,
}

const modelOptions = ref<any>(null)
const openParamSettingDialog = () => {
  ParamSettingDialogRef.value?.open(form_data.value.reranker_setting)
}
const deleteCondition = (index: number) => {
  const list = cloneDeep(props.nodeModel.properties.node_data.reranker_reference_list)
  list.splice(index, 1)
  set(props.nodeModel.properties.node_data, 'reranker_reference_list', list)
}
const wheel = (e: any) => {
  if (e.ctrlKey === true) {
    e.preventDefault()
    return true
  } else {
    e.stopPropagation()
    return true
  }
}
const form_data = computed({
  get: () => {
    if (props.nodeModel.properties.node_data) {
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
function refreshParam(data: any) {
  set(props.nodeModel.properties.node_data, 'reranker_setting', data)
}
function getSelectModel() {
  model.asyncGetSelectModel({ model_type: 'RERANKER' }).then((res: any) => {
    modelOptions.value = groupBy(res?.data, 'provider')
  })
}

const add_reranker_reference = () => {
  const list = cloneDeep(props.nodeModel.properties.node_data.reranker_reference_list)
  list.push([])
  set(props.nodeModel.properties.node_data, 'reranker_reference_list', list)
}
const rerankerNodeFormRef = ref()
const nodeCascaderRef = ref()
const validate = () => {
  return Promise.all([
    nodeCascaderRef.value ? nodeCascaderRef.value.validate() : Promise.resolve(''),
    rerankerNodeFormRef.value?.validate(),
  ]).catch((err: any) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}

onMounted(() => {
  getSelectModel()
  set(props.nodeModel, 'validate', validate)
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
.rounded-8 {
    border-radius: 8px;
}
.delete-btn:hover {
    color: #d93025;
}
.setting-btn {
  border-radius: 50%;
  width: 28px;
  height: 28px;
  &:hover {
    background-color: #f1f3f4;
  }
}
</style>