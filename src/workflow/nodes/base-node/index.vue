<template>
  <NodeContainer :nodeModel="nodeModel">
    <el-form
      @submit.prevent
      :model="form_data"
      label-position="top"
      require-asterisk-position="right"
      class="mb-24"
      label-width="auto"
      ref="baseNodeFormRef"
    >
      <el-form-item
        :label="$t('views.applicationWorkflow.nodes.baseNode.appName.label')"
        prop="name"
        :rules="{
          message: t('views.application.form.appName.requiredMessage'),
          trigger: 'blur',
          required: true,
        }"
      >
        <el-input
          v-model="form_data.name"
          maxlength="64"
          :placeholder="t('views.application.form.appName.placeholder')"
          show-word-limit
          @blur="form_data.name = form_data.name?.trim()"
          class="gemini-input"
        />
      </el-form-item>
      <el-form-item :label="$t('views.applicationWorkflow.nodes.baseNode.appDescription.label')">
        <el-input
          v-model="form_data.desc"
          :placeholder="$t('views.application.form.appDescription.placeholder')"
          :rows="3"
          type="textarea"
          maxlength="256"
          show-word-limit
          class="gemini-textarea"
        />
      </el-form-item>
      <el-form-item :label="$t('views.application.form.prologue')">
        <MdEditorMagnify
          @wheel="wheel"
          :title="$t('views.application.form.prologue')"
          v-model="form_data.prologue"
          style="height: 150px"
          @submitDialog="submitDialog"
          class="gemini-editor"
        />
      </el-form-item>

      <UserInputFieldTable ref="UserInputFieldTableFef" :node-model="nodeModel" />
      <ApiInputFieldTable ref="ApiInputFieldTableFef" :node-model="nodeModel" />


    </el-form>
  </NodeContainer>
</template>
<script setup lang="ts">
import { groupBy, set } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import type { FormInstance } from 'element-plus'
import { ref, computed, onMounted, nextTick } from 'vue'
import { MsgError, MsgSuccess, MsgWarning } from '@/utils/message'
import { t } from '@/locales'
import ApiInputFieldTable from './component/ApiInputFieldTable.vue'
import UserInputFieldTable from './component/UserInputFieldTable.vue'
import { useRoute } from 'vue-router'
import useStore from '@/stores'
const route = useRoute()

const {
  params: { id },
} = route as any
const { model } = useStore()
const props = defineProps<{ nodeModel: any }>()

const UserInputFieldTableFef = ref()
const ApiInputFieldTableFef = ref()

const form = {
  name: '',
  desc: '',
  prologue: t('views.application.form.defaultPrologue'),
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

function submitDialog(val: string) {
  set(props.nodeModel.properties.node_data, 'prologue', val)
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

const baseNodeFormRef = ref<FormInstance>()

const validate = () => {
  return baseNodeFormRef.value?.validate().catch((err) => {
    return Promise.reject({ node: props.nodeModel, errMessage: err })
  })
}



onMounted(() => {
  set(props.nodeModel, 'validate', validate)
})
</script>
<style lang="scss" scoped>
:deep(.el-form-item__label) {
  display: block;
  font-weight: 500;
  color: #303133;
}
.gemini-editor {
    border-radius: 8px;
    border: 1px solid #dcdfe6;
    overflow: hidden;
}
</style>