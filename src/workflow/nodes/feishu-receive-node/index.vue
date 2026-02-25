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
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.appId.label')">
          <el-input
            v-model="form_data.app_id"
            :placeholder="$t('views.applicationWorkflow.nodes.feishuReceiveNode.appId.placeholder')"
          />
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.appSecret.label')">
          <el-input
            v-model="form_data.app_secret"
            type="password"
            show-password
            :placeholder="$t('views.applicationWorkflow.nodes.feishuReceiveNode.appSecret.placeholder')"
          />
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.mode.label')">
          <el-radio-group v-model="form_data.mode">
            <el-radio value="ws">
              {{ $t('views.applicationWorkflow.nodes.feishuReceiveNode.mode.ws') }}
            </el-radio>
            <el-radio value="webhook">
              {{ $t('views.applicationWorkflow.nodes.feishuReceiveNode.mode.webhook') }}
            </el-radio>
          </el-radio-group>
          <div class="mode-tip">
            <el-text type="info" size="small">
              {{ form_data.mode === 'ws'
                ? $t('views.applicationWorkflow.nodes.feishuReceiveNode.mode.wsTip')
                : $t('views.applicationWorkflow.nodes.feishuReceiveNode.mode.webhookTip')
              }}
            </el-text>
          </div>
        </el-form-item>
        <el-form-item :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.chatFilter.label')">
          <el-select v-model="form_data.chat_type_filter" class="w-full">
            <el-option
              :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.chatFilter.all')"
              value="all"
            />
            <el-option
              :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.chatFilter.p2p')"
              value="p2p"
            />
            <el-option
              :label="$t('views.applicationWorkflow.nodes.feishuReceiveNode.chatFilter.group')"
              value="group"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <template #label>
            <div class="flex align-center">
              <span class="form-label mr-4">{{
                $t('views.applicationWorkflow.nodes.feishuReceiveNode.requireAt.label')
              }}</span>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.feishuReceiveNode.requireAt.tooltip') }}
                </template>
                <AppIcon iconName="app-warning" class="app-warning-icon"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <el-switch size="small" v-model="form_data.require_at" />
        </el-form-item>
        <el-form-item>
          <template #label>
            <div class="flex align-center">
              <span class="form-label mr-4">{{
                $t('views.applicationWorkflow.nodes.feishuReceiveNode.historyCount.label')
              }}</span>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.feishuReceiveNode.historyCount.tooltip') }}
                </template>
                <AppIcon iconName="app-warning" class="app-warning-icon"></AppIcon>
              </el-tooltip>
            </div>
          </template>
          <el-input-number
            v-model="form_data.history_count"
            :min="0"
            :max="50"
            :step="1"
            size="default"
          />
        </el-form-item>
      </el-form>
    </el-card>
  </NodeContainer>
</template>
<script setup lang="ts">
import { set } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import { ref, computed, onMounted } from 'vue'

const props = defineProps<{ nodeModel: any }>()

const form = {
  app_id: '',
  app_secret: '',
  mode: 'ws',
  chat_type_filter: 'all',
  require_at: false,
  history_count: 10,
}

const form_data = computed({
  get: () => {
    if (props.nodeModel.properties.node_data) {
      // 确保新增字段有默认值（兼容旧节点数据）
      const nd = props.nodeModel.properties.node_data
      if (typeof nd.require_at === 'undefined') {
        set(nd, 'require_at', false)
      }
      if (typeof nd.chat_type_filter === 'undefined') {
        set(nd, 'chat_type_filter', 'all')
      }
      if (typeof nd.history_count === 'undefined') {
        set(nd, 'history_count', 10)
      }
      return nd
    } else {
      set(props.nodeModel.properties, 'node_data', { ...form })
    }
    return props.nodeModel.properties.node_data
  },
  set: (value) => {
    set(props.nodeModel.properties, 'node_data', value)
  },
})

const formRef = ref()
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
  return Promise.resolve()
}

onMounted(() => {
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
.mode-tip {
  margin-top: 4px;
  line-height: 1.4;
}
</style>
