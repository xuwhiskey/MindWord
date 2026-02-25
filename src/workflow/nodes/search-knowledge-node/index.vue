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
        ref="knowledgeNodeFormRef"
      >
        <el-form-item>
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{ $t('views.chatLog.selectKnowledge') }}</span>
              <el-button type="primary" link @click="openknowledgeDialog">
                <el-icon><Plus /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="w-full">
            <el-select
              v-model="form_data.knowledge_id_list"
              multiple
              clearable
              filterable
              collapse-tags
              class="w-full mb-8 gemini-select"
              :placeholder="$t('views.application.form.relatedKnowledge.placeholder')"
            >
              <el-option
                v-for="item in safeKnowledgeList"
                :key="item.id"
                :label="item.name"
                :value="item.id"
              >
                <div class="flex align-center">
                  <KnowledgeIcon :type="item.type" class="mr-8" :size="18" />
                  <span class="ellipsis" :title="item.name">{{ item.name }}</span>
                </div>
              </el-option>
            </el-select>

            <el-text type="info" v-if="!safeKnowledgeIdList.length">
              {{ $t('views.application.form.relatedKnowledge.placeholder') }}
            </el-text>
            <template
              v-for="(item, index) in safeKnowledgeIdList"
              :key="index"
              v-else
            >
              <div class="flex-between border border-r-8 white-bg mb-4 knowledge-tag" style="padding: 6px 10px">
                <div class="flex align-center" style="line-height: 20px">
                  <KnowledgeIcon
                    :type="relatedObject(safeKnowledgeList, item, 'id')?.type"
                    class="mr-8"
                    :size="20"
                  />

                  <div class="ellipsis text-sm" :title="relatedObject(safeKnowledgeList, item, 'id')?.name">
                    {{ relatedObject(safeKnowledgeList, item, 'id')?.name }}
                  </div>
                </div>
                <el-button text circle size="small" @click="removeknowledge(item)" class="close-btn">
                  <el-icon><Close /></el-icon>
                </el-button>
              </div>
            </template>
          </div>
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
              <el-col :span="12" class="color-secondary lighter text-xs">{{
                $t('views.application.dialog.selectSearchMode')
              }}</el-col>
              <el-col :span="12" class="lighter font-bold text-xs">
                {{
                  $t(SearchMode[form_data.knowledge_setting.search_mode as keyof typeof SearchMode])
                }}</el-col
              >
              <el-col :span="12" class="color-secondary lighter text-xs mt-4">
                {{ $t('views.application.dialog.similarityThreshold') }}</el-col
              >
              <el-col :span="12" class="lighter font-bold text-xs mt-4">
                {{ form_data.knowledge_setting.similarity?.toFixed(3) }}</el-col
              >
              <el-col :span="12" class="color-secondary lighter text-xs mt-4">{{
                $t('views.application.dialog.topReferences')
              }}</el-col>
              <el-col :span="12" class="lighter font-bold text-xs mt-4"> {{ form_data.knowledge_setting.top_n }}</el-col>
              <el-col :span="12" class="color-secondary lighter text-xs mt-4">
                {{ $t('views.application.dialog.maxCharacters') }}</el-col
              >
              <el-col :span="12" class="lighter font-bold text-xs mt-4">
                {{ form_data.knowledge_setting.max_paragraph_char_number }}</el-col
              >
            </el-row>
          </div>
        </el-form-item>
        <el-form-item
          prop="question_reference_address"
          :rules="{
            message: $t(
              'views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.requiredMessage',
            ),
            trigger: 'blur',
            required: true,
          }"
        >
           <template #label>
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.label') }}</span>
           </template>
          <NodeCascader
            ref="nodeCascaderRef"
            :nodeModel="nodeModel"
            class="w-full gemini-cascader"
            :placeholder="
              $t('views.applicationWorkflow.nodes.searchKnowledgeNode.searchQuestion.placeholder')
            "
            v-model="form_data.question_reference_address"
            :teleported="true"
          />
        </el-form-item>
        <el-form-item
          prop="show_knowledge"
          :rules="{
            message: $t(
              'views.applicationWorkflow.nodes.searchKnowledgeNode.showKnowledge.requiredMessage',
            ),
            trigger: 'blur',
            required: true,
          }"
          @click.prevent
        >
           <template #label>
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.searchKnowledgeNode.showKnowledge.label') }}</span>
           </template>
          <el-switch size="small" v-model="form_data.show_knowledge" />
        </el-form-item>
      </el-form>
    </el-card>
    <ParamSettingDialog ref="ParamSettingDialogRef" @refresh="refreshParam" />
    <AddknowledgeDialog
      ref="AddknowledgeDialogRef"
      @addData="addKnowledge"
      :data="knowledgeList"
      :loading="knowledgeLoading"
    />
  </NodeContainer>
</template>
<script setup lang="ts">
import { set } from 'lodash'

import NodeContainer from '@/workflow/common/NodeContainer.vue'
import NodeCascader from '@/workflow/common/NodeCascader.vue'
import AddknowledgeDialog from '@/views/application/component/AddKnowledgeDialog.vue'
import ParamSettingDialog from '@/views/application/component/ParamSettingDialog.vue'
import type { FormInstance } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import { relatedObject } from '@/utils/array'
import { SearchMode } from '@/enums/application'
import useStore from '@/stores'
const { knowledge, application, user } = useStore()

const props = defineProps<{ nodeModel: any }>()
const nodeCascaderRef = ref()
const form = {
  knowledge_id_list: [],
  knowledge_setting: {
    top_n: 3,
    similarity: 0.6,
    max_paragraph_char_number: 5000,
    search_mode: 'embedding',
  },
  question_reference_address: [],
  show_knowledge: true,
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

const knowledgeNodeFormRef = ref<FormInstance>()
const ParamSettingDialogRef = ref<InstanceType<typeof ParamSettingDialog>>()
const AddknowledgeDialogRef = ref<InstanceType<typeof AddknowledgeDialog>>()
const knowledgeList = ref<any>([])
const knowledgeLoading = ref(false)
// 兜底：模板中始终使用数组，避免 undefined.find 等报错
const safeKnowledgeList = computed(() => {
  const raw = knowledgeList.value
  return Array.isArray(raw) ? raw : []
})
const safeKnowledgeIdList = computed(() => {
  const raw = form_data.value?.knowledge_id_list
  return Array.isArray(raw) ? raw : []
})

function refreshParam(data: any) {
  set(props.nodeModel.properties.node_data, 'knowledge_setting', data.knowledge_setting)
}

const openParamSettingDialog = () => {
  ParamSettingDialogRef.value?.open(form_data.value, 'WORK_FLOW')
}

function removeknowledge(id: any) {
  const nodeData = props.nodeModel.properties?.node_data
  if (!nodeData) return
  const raw = nodeData.knowledge_id_list
  const list = Array.isArray(raw) ? raw.filter((v: any) => v !== id) : []
  set(props.nodeModel.properties.node_data, 'knowledge_id_list', list)
}

function addKnowledge(val: Array<any>) {
  set(
    props.nodeModel.properties.node_data,
    'knowledge_id_list',
    val.map((item) => item.id),
  )
  knowledgeList.value = val
}

function openknowledgeDialog() {
  if (AddknowledgeDialogRef.value) {
    const ids = form_data.value?.knowledge_id_list
    AddknowledgeDialogRef.value.open(Array.isArray(ids) ? ids : [])
  }
}

const validate = () => {
  return Promise.all([
    nodeCascaderRef.value.validate(),
    knowledgeNodeFormRef.value?.validate(),
  ]).catch((err) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}

onMounted(() => {
  // 兼容旧配置：knowledge_list 可能不存在，统一兜底为 []
  const rawList = props.nodeModel.properties?.node_data?.knowledge_list
  knowledgeList.value = Array.isArray(rawList) ? rawList : []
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
.setting-btn {
  border-radius: 50%;
  width: 28px;
  height: 28px;
  &:hover {
    background-color: #f1f3f4;
  }
}
.border-r-8 {
    border-radius: 8px;
}
.knowledge-tag {
    transition: all 0.2s;
    &:hover {
        background-color: #f8f9fa;
        border-color: #dcdfe6;
    }
}
.close-btn:hover {
    background-color: #e8eaed;
}
</style>