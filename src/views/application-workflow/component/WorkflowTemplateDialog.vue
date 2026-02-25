<template>
  <el-dialog
    v-model="visible"
    title="工作流模板"
    width="600px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <!-- Built-in templates -->
    <div class="template-section">
      <h4 class="template-section-title">内置模板</h4>
      <div class="template-list">
        <div
          v-for="(tpl, idx) in builtinList"
          :key="'builtin-' + idx"
          class="template-item"
        >
          <div class="template-info">
            <span class="template-name">{{ tpl.name }}</span>
            <el-text type="info" size="small" class="template-desc">{{ tpl.description }}</el-text>
          </div>
          <el-button size="small" type="primary" @click="useTemplate(tpl, 'builtin')">
            使用
          </el-button>
        </div>
      </div>
    </div>

    <!-- User templates -->
    <div class="template-section">
      <h4 class="template-section-title">我的模板</h4>
      <div v-if="userTemplates.length === 0" class="template-empty">
        <el-text type="info">暂无自定义模板</el-text>
      </div>
      <div class="template-list">
        <div
          v-for="tpl in userTemplates"
          :key="tpl.id"
          class="template-item"
        >
          <div class="template-info">
            <span class="template-name">{{ tpl.name }}</span>
            <el-text type="info" size="small" class="template-desc">{{ tpl.description }}</el-text>
          </div>
          <div class="template-actions">
            <el-button size="small" type="primary" @click="useTemplate(tpl, 'user')">
              使用
            </el-button>
            <el-button size="small" type="danger" plain @click="handleDelete(tpl)">
              删除
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- Save current workflow as template -->
    <div class="template-section template-save-section">
      <el-button @click="showSaveDialog = true">
        <el-icon class="mr-4"><Document /></el-icon>
        保存当前工作流为模板
      </el-button>
    </div>

    <!-- Save dialog -->
    <el-dialog
      v-model="showSaveDialog"
      title="保存为模板"
      width="400px"
      append-to-body
      :close-on-click-modal="false"
    >
      <el-form :model="saveForm" label-width="80px">
        <el-form-item label="模板名称">
          <el-input v-model="saveForm.name" placeholder="请输入模板名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="saveForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入模板描述（可选）"
            maxlength="200"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showSaveDialog = false">取消</el-button>
        <el-button type="primary" :loading="saveLoading" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { Document } from '@element-plus/icons-vue'
import { MsgSuccess, MsgConfirm } from '@/utils/message'
import { builtinTemplates, applyTemplate } from '@/workflow/common/workflow-templates'
import WorkflowTemplateAPI from '@/api/application/workflow-template'

const emit = defineEmits<{
  (e: 'apply', data: { nodes: any[]; edges: any[] }): void
}>()

const visible = ref(false)
const userTemplates = ref<any[]>([])
const loading = ref(false)
const saveLoading = ref(false)
const showSaveDialog = ref(false)
const saveForm = reactive({ name: '', description: '' })

const builtinList = builtinTemplates

// Expose: the parent provides getGraphData via this ref
const getGraphDataFn = ref<(() => any) | null>(null)

function open(getGraphData?: () => any) {
  visible.value = true
  if (getGraphData) {
    getGraphDataFn.value = getGraphData
  }
  loadUserTemplates()
}

async function loadUserTemplates() {
  try {
    const res = await WorkflowTemplateAPI.listTemplates(loading)
    userTemplates.value = res.data || []
  } catch {
    userTemplates.value = []
  }
}

function useTemplate(tpl: any, type: 'builtin' | 'user') {
  MsgConfirm('提示', '应用模板将替换当前工作流，是否继续？', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
    .then(() => {
      let workflowData: any
      if (type === 'builtin') {
        workflowData = applyTemplate(tpl)
      } else {
        // User templates already have real data; apply ID replacement for safety
        workflowData = applyTemplate({ workflow: tpl.workflow_data })
      }
      emit('apply', workflowData)
      visible.value = false
    })
    .catch(() => {})
}

function handleDelete(tpl: any) {
  MsgConfirm('提示', `确定删除模板「${tpl.name}」吗？`, {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
    .then(async () => {
      try {
        await WorkflowTemplateAPI.deleteTemplate(tpl.id, loading)
        MsgSuccess('删除成功')
        loadUserTemplates()
      } catch {
        // error handled by request interceptor
      }
    })
    .catch(() => {})
}

async function handleSave() {
  if (!saveForm.name.trim()) {
    return
  }
  if (!getGraphDataFn.value) return

  const workflowData = getGraphDataFn.value()
  saveLoading.value = true
  try {
    await WorkflowTemplateAPI.saveTemplate({
      name: saveForm.name.trim(),
      description: saveForm.description.trim(),
      workflow_data: workflowData,
    }, saveLoading)
    MsgSuccess('模板保存成功')
    showSaveDialog.value = false
    saveForm.name = ''
    saveForm.description = ''
    loadUserTemplates()
  } catch {
    // error handled by request interceptor
  } finally {
    saveLoading.value = false
  }
}

defineExpose({ open })
</script>

<style scoped lang="scss">
.template-section {
  margin-bottom: 20px;
}
.template-section-title {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: var(--el-text-color-primary);
}
.template-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.template-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  &:hover {
    border-color: var(--el-color-primary-light-5);
    background: var(--el-fill-color-light);
  }
}
.template-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}
.template-name {
  font-weight: 500;
  font-size: 14px;
}
.template-desc {
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.template-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}
.template-empty {
  text-align: center;
  padding: 16px 0;
}
.template-save-section {
  text-align: center;
  padding-top: 8px;
  border-top: 1px solid var(--el-border-color-lighter);
}
</style>
