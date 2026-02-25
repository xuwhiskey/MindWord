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
      >
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuSendNode.appId.label')">
          <el-input
            v-model="form_data.app_id"
            :placeholder="$t('views.applicationWorkflow.nodes.feishuSendNode.appId.placeholder')"
          />
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuSendNode.appSecret.label')">
          <el-input
            v-model="form_data.app_secret"
            type="password"
            show-password
            :placeholder="$t('views.applicationWorkflow.nodes.feishuSendNode.appSecret.placeholder')"
          />
        </el-form-item>
        <el-form-item>
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.feishuSendNode.target.label') }}</span>
              <el-select
                v-model="form_data.target_type"
                size="small"
                style="width: 100px"
                class="gemini-select-small"
              >
                <el-option
                  :label="$t('views.applicationWorkflow.nodes.replyNode.replyContent.reference')"
                  value="referencing"
                />
                <el-option
                  :label="$t('common.custom')"
                  value="custom"
                />
              </el-select>
            </div>
          </template>
          <NodeCascader
            v-if="form_data.target_type === 'referencing'"
            ref="nodeCascaderRef"
            :nodeModel="nodeModel"
            class="w-full"
            :placeholder="$t('views.applicationWorkflow.variable.placeholder')"
            v-model="form_data.receive_id_ref"
            :teleported="true"
          />
          <el-input
            v-else
            v-model="form_data.receive_id"
            :placeholder="$t('views.applicationWorkflow.nodes.feishuSendNode.target.placeholder')"
          />
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuSendNode.receiveIdType.label')">
          <el-select v-model="form_data.receive_id_type" class="w-full">
            <el-option label="chat_id" value="chat_id" />
            <el-option label="open_id" value="open_id" />
            <el-option label="user_id" value="user_id" />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuSendNode.msgType.label')">
          <el-select v-model="form_data.msg_type" class="w-full">
            <el-option
              :label="$t('views.applicationWorkflow.nodes.feishuSendNode.msgType.text')"
              value="text"
            />
            <el-option
              :label="$t('views.applicationWorkflow.nodes.feishuSendNode.msgType.interactive')"
              value="interactive"
            />
          </el-select>
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuSendNode.content.label')">
          <MdEditorMagnify
            @wheel="wheel"
            :title="$t('views.applicationWorkflow.nodes.feishuSendNode.content.label')"
            v-model="form_data.content"
            style="height: 120px"
            @submitDialog="submitContentDialog"
            :placeholder="$t('views.applicationWorkflow.nodes.feishuSendNode.content.placeholder')"
            class="gemini-editor"
          />
        </el-form-item>
        <el-form-item>
          <template #label>
            <div class="flex-between">
              <span class="form-label">{{ $t('views.applicationWorkflow.nodes.feishuSendNode.replyTo.label') }}</span>
              <el-select
                v-model="form_data.reply_type"
                size="small"
                style="width: 100px"
                class="gemini-select-small"
              >
                <el-option
                  :label="$t('views.applicationWorkflow.nodes.replyNode.replyContent.reference')"
                  value="referencing"
                />
                <el-option
                  :label="$t('common.custom')"
                  value="custom"
                />
                <el-option
                  :label="$t('views.applicationWorkflow.nodes.feishuSendNode.replyTo.none')"
                  value="none"
                />
              </el-select>
            </div>
          </template>
          <NodeCascader
            v-if="form_data.reply_type === 'referencing'"
            ref="replyMsgCascaderRef"
            :nodeModel="nodeModel"
            class="w-full"
            :placeholder="$t('views.applicationWorkflow.variable.placeholder')"
            v-model="form_data.reply_message_id_ref"
            :teleported="true"
          />
          <el-input
            v-else-if="form_data.reply_type === 'custom'"
            v-model="form_data.reply_message_id"
            placeholder="om_xxx"
          />
        </el-form-item>
        <el-form-item @click.prevent>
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
import { set } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import NodeCascader from '@/workflow/common/NodeCascader.vue'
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

const form = {
  app_id: '',
  app_secret: '',
  target_type: 'referencing',
  receive_id: '',
  receive_id_ref: [],
  receive_id_type: 'chat_id',
  msg_type: 'text',
  content: '',
  reply_type: 'none',
  reply_message_id: '',
  reply_message_id_ref: [],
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

function submitContentDialog(val: string) {
  set(props.nodeModel.properties.node_data, 'content', val)
}

const formRef = ref()
const nodeCascaderRef = ref()
const replyMsgCascaderRef = ref()

const validate = () => {
  if (!form_data.value.app_id) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: 'App ID is required',
    })
  }
  if (!form_data.value.app_secret) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: 'App Secret is required',
    })
  }
  if (!form_data.value.content) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: 'Message content is required',
    })
  }
  return Promise.resolve()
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
</style>
