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
      >
        <el-form-item
          :label="$t('views.applicationWorkflow.nodes.documentGenerateNode.content')"
          :rules="{
            type: 'array',
            required: true,
            message: $t('views.applicationWorkflow.variable.ReferencingRequired'),
            trigger: 'change',
          }"
        >
          <NodeCascader
            ref="nodeCascaderRef"
            :nodeModel="nodeModel"
            class="w-full gemini-cascader"
            :placeholder="$t('views.applicationWorkflow.variable.placeholder')"
            v-model="form_data.content_ref"
            :teleported="true"
          />
        </el-form-item>

        <el-form-item
          :label="$t('views.applicationWorkflow.nodes.documentGenerateNode.outputFormat')"
        >
          <el-checkbox-group v-model="form_data.output_formats">
            <el-checkbox label="docx">Word (.docx)</el-checkbox>
            <el-checkbox label="xlsx">Excel (.xlsx)</el-checkbox>
          </el-checkbox-group>
        </el-form-item>

        <el-form-item label="">
          <el-input
            v-model="form_data.filename_prefix"
            placeholder="文件名前缀（可选）"
            clearable
          />
        </el-form-item>
      </el-form>
    </el-card>
  </NodeContainer>
</template>

<script setup lang="ts">
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import { computed } from 'vue'
import { set } from 'lodash'
import NodeCascader from '@/workflow/common/NodeCascader.vue'

const props = defineProps<{ nodeModel: any }>()

const form = {
  content_ref: ['start-node', 'question'],
  output_formats: ['docx', 'xlsx'],
  filename_prefix: '',
  is_result: false,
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
</script>

<style lang="scss" scoped>
.gemini-card {
  border-radius: 16px;
  border: 1px solid #e3e5e8;
  --el-card-padding: 16px;
}
</style>
