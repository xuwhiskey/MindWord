<template>
  <NodeContainer :nodeModel="nodeModel">
    <el-form
      @submit.prevent
      :model="form_data"
      label-position="top"
      require-asterisk-position="right"
      label-width="auto"
      ref="replyNodeFormRef"
      hide-required-asterisk
    >
      <template v-for="(item, index) in form_data.variable_list" :key="item.id">
        <el-card shadow="never" class="card-never mb-12 gemini-card" style="--el-card-padding: 16px">
          <el-form-item>
            <template #label>
              <div class="flex-between">
                <div class="form-label">
                  {{ $t('views.applicationWorkflow.variable.label') }}
                  <span class="color-danger">*</span>
                </div>
                <el-button text @click="deleteVariable(index)" v-if="form_data.variable_list.length > 1" class="delete-btn">
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </template>
            <NodeCascader
              ref="nodeCascaderRef"
              :nodeModel="nodeModel"
              class="w-full gemini-cascader"
              :placeholder="$t('views.applicationWorkflow.variable.placeholder')"
              v-model="item.fields"
              :global="true"
              @change="variableChange(item)"
              :teleported="true"
            />
          </el-form-item>
          <div class="flex-between mb-8">
            <span class="lighter form-label"
              >{{ $t('views.applicationWorkflow.nodes.variableAssignNode.assign')
              }}<span class="color-danger ml-4">*</span></span
            >
            <el-select v-model="item.source" size="small" style="width: 85px" class="gemini-select-small">
              <el-option :label="$t('views.applicationWorkflow.nodes.replyNode.replyContent.reference')" value="referencing" />
              <el-option :label="$t('common.custom')" value="custom" />
            </el-select>
          </div>

          <div v-if="item.source === 'custom'" class="flex w-full">
            <el-select
              v-model="item.type"
              style="max-width: 90px"
              class="mr-8 gemini-select"
              @change="form_data.variable_list[index].value = null"
            >
              <el-option v-for="item in typeOptions" :key="item" :label="item" :value="item" />
            </el-select>
            <el-form-item
              v-if="item.type === 'string'"
              :prop="'variable_list.' + index + '.value'"
              :rules="{ message: t('common.inputPlaceholder'), trigger: 'blur', required: true }"
              class="w-full mb-0"
            >
              <el-input
                v-model="item.value"
                :placeholder="$t('common.inputPlaceholder')"
                show-word-limit
                clearable
                @wheel="wheel"
              ></el-input>
            </el-form-item>
            </div>
          <el-form-item v-else class="mb-0">
            <NodeCascader
              ref="nodeCascaderRef2"
              :nodeModel="nodeModel"
              class="w-full gemini-cascader"
              :placeholder="$t('views.applicationWorkflow.variable.placeholder')"
              v-model="item.reference"
              :teleported="true"
            />
          </el-form-item>
        </el-card>
      </template>

      <el-button link type="primary" @click="addVariable">
        <el-icon class="mr-4"><Plus /></el-icon>
        {{ $t('common.add') }}
      </el-button>
    </el-form>
  </NodeContainer>
</template>
<script setup lang="ts">
import { cloneDeep, set } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import NodeCascader from '@/workflow/common/NodeCascader.vue'
import { computed, onMounted, ref } from 'vue'
import { isLastNode } from '@/workflow/common/data'
import { randomId } from '@/utils/common'
import { t } from '@/locales'

const props = defineProps<{ nodeModel: any }>()

const typeOptions = ['string', 'num', 'json']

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
  variable_list: [
    {
      id: randomId(),
      fields: [],
      value: null,
      reference: [],
      type: 'string',
      source: 'custom',
      name: ''
    }
  ]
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
  }
})

function submitDialog(val: string) {
  set(props.nodeModel.properties.node_data, 'content', val)
}

const replyNodeFormRef = ref()
const nodeCascaderRef = ref()
const nodeCascaderRef2 = ref()

const validate = async () => {
  // console.log(replyNodeFormRef.value.validate())
  let ps = [
    replyNodeFormRef.value?.validate(),
    ...nodeCascaderRef.value.map((item: any) => item.validate())
  ]
  if (nodeCascaderRef2.value) {
    ps = [...ps, ...nodeCascaderRef.value.map((item: any) => item.validate())]
  }
  return Promise.all(ps).catch((err: any) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}

function addVariable() {
  const list = cloneDeep(props.nodeModel.properties.node_data.variable_list)
  const obj = {
    id: randomId(),
    fields: [],
    value: null,
    reference: [],
    type: 'string',
    source: 'custom',
    name: ''
  }
  list.push(obj)
  set(props.nodeModel.properties.node_data, 'variable_list', list)
}

function deleteVariable(index: number) {
  const list = cloneDeep(props.nodeModel.properties.node_data.variable_list)
  list.splice(index, 1)
  set(props.nodeModel.properties.node_data, 'variable_list', list)
}

function variableChange(item: any) {
  props.nodeModel.graphModel.nodes.map((node: any) => {
    if (node.id === 'start-node') {
      node.properties.config.globalFields.forEach((field: any) => {
        if (field.value === item.fields[1]) {
          item.name = field.label
        }
      })
    }
  })
}

onMounted(() => {
  if (typeof props.nodeModel.properties.node_data?.is_result === 'undefined') {
    if (isLastNode(props.nodeModel)) {
      set(props.nodeModel.properties.node_data, 'is_result', true)
    }
  }

  set(props.nodeModel, 'validate', validate)
})
</script>
<style lang="scss" scoped>
.gemini-card {
  border-radius: 16px;
  border: 1px solid #e3e5e8;
  --el-card-padding: 16px;
}
.gemini-editor {
    border-radius: 8px;
    border: 1px solid #dcdfe6;
    overflow: hidden;
}
.form-label {
    font-weight: 500;
    color: #303133;
}
.delete-btn:hover {
    color: #d93025;
}
</style>