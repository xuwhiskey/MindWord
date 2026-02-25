<template>
  <NodeContainer :nodeModel="nodeModel">
    <h5 class="title-decoration-1 mb-16">{{ $t('views.applicationWorkflow.nodeSetting') }}</h5>
    <h5 class="lighter mb-8 section-label">{{ $t('common.param.inputParam') }}</h5>
    <el-form
      @submit.prevent
      ref="ToolNodeFormRef"
      :model="chat_data"
      label-position="top"
      require-asterisk-position="right"
      hide-required-asterisk
    >
      <el-card shadow="never" class="card-never mb-16 gemini-card">
        <div v-if="chat_data.input_field_list?.length > 0">
          <template v-for="(item, index) in chat_data.input_field_list" :key="index">
            <el-form-item
              :prop="'input_field_list.' + index + '.value'"
              :rules="{
                required: item.is_required,
                message:
                  item.source === 'reference'
                    ? $t('views.tool.form.param.selectPlaceholder')
                    : $t('views.tool.form.param.inputPlaceholder'),
                trigger: 'blur'
              }"
            >
              <template #label>
                <div class="flex-between">
                  <div class="flex align-center">
                    <span class="flex form-label">
                      <auto-tooltip :content="item.name" style="max-width: 130px">
                        {{ item.name }}
                      </auto-tooltip>
                      <span class="color-danger ml-4" v-if="item.is_required">*</span>
                    </span>
                    <el-tag type="info" class="info-tag ml-8 rounded-pill">{{ item.type }}</el-tag>
                  </div>
                  <div>
                    <el-button text @click="deleteField(index)" style="margin-left: 4px !important" class="delete-btn">
                      <el-icon>
                        <Delete />
                      </el-icon>
                    </el-button>
                  </div>
                </div>
              </template>
              <NodeCascader
                v-if="item.source === 'reference'"
                ref="nodeCascaderRef"
                :nodeModel="nodeModel"
                class="w-full gemini-cascader"
                :placeholder="$t('views.tool.form.param.selectPlaceholder')"
                v-model="item.value"
                :width="100"
              />
              <el-input
                v-else
                v-model="item.value"
                :placeholder="$t('views.tool.form.param.inputPlaceholder')"
              />
            </el-form-item>
          </template>
        </div>

        <el-text type="info" v-else class="p-8 block text-center"> {{ $t('common.noData') }} </el-text>
      </el-card>

      <h5 class="lighter mb-8 section-label">
        {{ $t('views.tool.form.param.code') }}
      </h5>
      <div class="mb-16 gemini-code-container" v-if="showEditor">
        <CodemirrorEditor
          :title="$t('views.tool.form.param.code')"
          v-model="chat_data.code"
          @wheel="wheel"
          style="height: 130px !important"
          @submitDialog="submitCodemirrorEditor"
        />
      </div>

      <el-form-item
        @click.prevent
      >
        <template #label>
          <div class="flex align-center">
            <div class="mr-4 form-label">
              <span>{{
                $t('views.applicationWorkflow.nodes.aiChatNode.returnContent.label')
              }}</span>
            </div>
            <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
              <template #content>
                {{ $t('views.applicationWorkflow.nodes.aiChatNode.returnContent.tooltip') }}
              </template>
              <AppIcon iconName="app-warning" class="app-warning-icon"></AppIcon>
            </el-tooltip>
          </div>
        </template>
        <el-switch size="small" v-model="chat_data.is_result" />
      </el-form-item>
    </el-form>
  </NodeContainer>
</template>
<script setup lang="ts">
import { cloneDeep, set } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import NodeCascader from '@/workflow/common/NodeCascader.vue'
import type { FormInstance } from 'element-plus'
import { ref, computed, onMounted } from 'vue'
import { isLastNode } from '@/workflow/common/data'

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
const nodeCascaderRef = ref()

const form = {
  code: '',
  input_field_list: [],
  is_result: false
}

const showEditor = ref(false)

const chat_data = computed({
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
  }
})

const ToolNodeFormRef = ref<FormInstance>()

const validate = () => {
  return ToolNodeFormRef.value?.validate().catch((err) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}

function submitCodemirrorEditor(val: string) {
  set(props.nodeModel.properties.node_data, 'code', val)
}

function deleteField(index: any) {
  const list: any = cloneDeep(props.nodeModel.properties.node_data.input_field_list)
  list.splice(index, 1)
  set(props.nodeModel.properties.node_data, 'input_field_list', list)
}

onMounted(() => {
  if (typeof props.nodeModel.properties.node_data?.is_result === 'undefined') {
    if (isLastNode(props.nodeModel)) {
      set(props.nodeModel.properties.node_data, 'is_result', true)
    }
  }
  set(props.nodeModel, 'validate', validate)
  setTimeout(() => {
    showEditor.value = true
  }, 100)
})
</script>
<style lang="scss">
.gemini-card {
  border-radius: 16px;
  border: 1px solid #e3e5e8;
  --el-card-padding: 16px;
}
.gemini-code-container {
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid #dcdfe6;
}
.rounded-pill {
    border-radius: 12px;
}
.section-label {
    font-size: 13px;
    font-weight: 500;
    color: #5f6368;
    text-transform: uppercase;
}
.form-label {
    font-weight: 500;
    color: #303133;
}
.delete-btn:hover {
    color: #d93025;
}
</style>