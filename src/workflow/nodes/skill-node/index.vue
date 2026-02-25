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
        hide-required-asterisk
      >
        <!-- AI 模型选择：单工具模式 / 智能体对话模型 -->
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
                <span>{{ currentMode === 'agent'
                  ? $t('views.applicationWorkflow.nodes.skillNode.chatModel')
                  : $t('views.application.form.aiModel.label') }}</span>
                <span class="color-danger ml-4">*</span>
                <el-tooltip v-if="currentMode === 'agent'" effect="dark" placement="right" popper-class="max-w-200">
                  <template #content>
                    {{ $t('views.applicationWorkflow.nodes.skillNode.chatModelTip') }}
                  </template>
                  <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
                </el-tooltip>
              </div>
            </div>
          </template>
          <ModelSelect
            @change="model_change"
            @wheel="wheel"
            v-model="form_data.model_id"
            :placeholder="$t('views.application.form.aiModel.placeholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'LLM'"
            class="gemini-input"
          ></ModelSelect>
        </el-form-item>

        <!-- 工具模型（仅智能体模式） -->
        <el-form-item v-if="currentMode === 'agent'">
          <template #label>
            <div class="flex-between w-full">
              <div class="form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.skillNode.toolModel') }}</span>
                <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                  <template #content>
                    {{ $t('views.applicationWorkflow.nodes.skillNode.toolModelTip') }}
                  </template>
                  <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
                </el-tooltip>
              </div>
            </div>
          </template>
          <ModelSelect
            @wheel="wheel"
            v-model="form_data.tool_model_id"
            :placeholder="$t('views.applicationWorkflow.nodes.skillNode.toolModelPlaceholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'LLM'"
            class="gemini-input"
            clearable
          ></ModelSelect>
        </el-form-item>

        <!-- 判断模型（仅智能体模式） -->
        <el-form-item v-if="currentMode === 'agent'">
          <template #label>
            <div class="flex-between w-full">
              <div class="form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.skillNode.judgeModel') }}</span>
                <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                  <template #content>
                    {{ $t('views.applicationWorkflow.nodes.skillNode.judgeModelTip') }}
                  </template>
                  <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
                </el-tooltip>
              </div>
            </div>
          </template>
          <ModelSelect
            @wheel="wheel"
            v-model="form_data.judge_model_id"
            :placeholder="$t('views.applicationWorkflow.nodes.skillNode.judgeModelPlaceholder')"
            :options="modelOptions"
            @submitModel="getSelectModel"
            showFooter
            :model-type="'LLM'"
            class="gemini-input"
            clearable
          ></ModelSelect>
        </el-form-item>

        <!-- 执行模式选择 -->
        <el-form-item>
          <template #label>
            <div class="flex-between w-full">
              <div class="form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.skillNode.executionMode') }}</span>
              </div>
            </div>
          </template>
          <el-radio-group v-model="currentMode" class="w-full">
            <el-radio-button value="single">
              {{ $t('views.applicationWorkflow.nodes.skillNode.singleMode') }}
            </el-radio-button>
            <el-radio-button value="agent">
              {{ $t('views.applicationWorkflow.nodes.skillNode.agentMode') }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <!-- 智能体模式设置 -->
        <div v-if="currentMode === 'agent'" class="agent-mode-section">
          <!-- 说明 -->
          <div class="agent-mode-info">
            <div class="agent-mode-info-title">
              <el-icon><MagicStick /></el-icon>
              <span>{{ $t('views.applicationWorkflow.nodes.skillNode.agentMode') }}</span>
            </div>
            <div class="agent-mode-info-desc">
              {{ $t('views.applicationWorkflow.nodes.skillNode.agentModeDesc') }}
            </div>
          </div>

          <!-- 最大迭代次数 -->
          <el-form-item class="mt-12">
            <template #label>
              <div class="form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.skillNode.maxIterations') }}</span>
                <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                  <template #content>
                    {{ $t('views.applicationWorkflow.nodes.skillNode.maxIterationsTip') }}
                  </template>
                  <AppIcon iconName="app-warning" class="app-warning-icon ml-4"></AppIcon>
                </el-tooltip>
              </div>
            </template>
            <el-input-number
              v-model="maxIterations"
              :min="1"
              :max="20"
              :step="1"
              size="default"
              controls-position="right"
            />
          </el-form-item>

          <!-- 技能选择区域 -->
          <div class="agent-skills-section">
            <div class="agent-skills-header" @click="skillsExpanded = !skillsExpanded">
              <div class="agent-skills-header-left">
                <span class="form-label">
                  {{ $t('views.applicationWorkflow.nodes.skillNode.enabledSkills') }}
                </span>
                <span class="agent-skills-count">
                  {{ enabledSkillCount }} / {{ skillList.length }}
                </span>
              </div>
              <div class="agent-skills-header-right">
                <el-icon :class="{ 'is-rotated': skillsExpanded }"><ArrowRight /></el-icon>
              </div>
            </div>

            <!-- 折叠内容 -->
            <div v-show="skillsExpanded" class="agent-skills-body">
              <!-- 全选/取消全选 -->
              <div class="agent-skills-actions">
                <el-link type="primary" :underline="false" @click.stop="selectAllSkills">
                  {{ $t('views.applicationWorkflow.nodes.skillNode.selectAll') }}
                </el-link>
                <el-divider direction="vertical" />
                <el-link type="info" :underline="false" @click.stop="deselectAllSkills">
                  {{ $t('views.applicationWorkflow.nodes.skillNode.deselectAll') }}
                </el-link>
              </div>

              <!-- 加载状态 -->
              <div v-if="loading" class="skill-loading">
                <el-icon class="is-loading"><Loading /></el-icon>
              </div>

              <!-- 技能复选框列表（分页） -->
              <div v-else class="agent-skills-list">
                <div
                  v-for="skill in pagedSkillList"
                  :key="skill.id"
                  class="agent-skill-item"
                  @click="toggleSkill(skill.id)"
                >
                  <el-checkbox
                    :model-value="isSkillEnabled(skill.id)"
                    @change="(val: boolean) => toggleSkillValue(skill.id, val)"
                    @click.stop
                  />
                  <span class="agent-skill-item-emoji">{{ skill.emoji }}</span>
                  <div class="agent-skill-item-text">
                    <span class="agent-skill-item-name">{{ skill.name }}</span>
                    <span class="agent-skill-item-desc">{{ skill.description }}</span>
                  </div>
                </div>
              </div>

              <!-- 分页控件 -->
              <div v-if="totalPages > 1" class="agent-skills-pagination">
                <el-button
                  :icon="ArrowLeft"
                  size="small"
                  text
                  :disabled="skillPage <= 0"
                  @click.stop="skillPage--"
                />
                <span class="agent-skills-page-info">{{ skillPage + 1 }} / {{ totalPages }}</span>
                <el-button
                  :icon="ArrowRightIcon"
                  size="small"
                  text
                  :disabled="skillPage >= totalPages - 1"
                  @click.stop="skillPage++"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- 技能选择（仅单工具模式） -->
        <el-form-item
          v-if="currentMode === 'single'"
          prop="skill_id"
          :rules="{
            required: currentMode === 'single',
            message: $t('views.applicationWorkflow.nodes.skillNode.noSkills'),
            trigger: 'change',
          }"
        >
          <template #label>
            <div class="flex-between w-full">
              <div class="form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.skillNode.skillList') }}</span>
                <span class="color-danger ml-4">*</span>
              </div>
            </div>
          </template>

          <!-- 加载状态 -->
          <div v-if="loading" class="skill-loading">
            <el-icon class="is-loading"><Loading /></el-icon>
          </div>

          <!-- 技能下拉选择 -->
          <el-select
            v-else
            v-model="form_data.skill_id"
            :placeholder="$t('views.applicationWorkflow.nodes.skillNode.selectSkill')"
            class="w-full"
            @wheel="wheel"
            clearable
          >
            <el-option
              v-for="skill in skillList"
              :key="skill.id"
              :label="skill.emoji + ' ' + skill.name"
              :value="skill.id"
            >
              <div class="skill-option">
                <span class="skill-option-emoji">{{ skill.emoji }}</span>
                <div class="skill-option-text">
                  <span class="skill-option-name">{{ skill.name }}</span>
                  <span class="skill-option-desc">{{ skill.description }}</span>
                </div>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- 选中技能的详情（仅单工具模式） -->
        <div v-if="currentMode === 'single' && selectedSkill" class="skill-detail">
          <div class="skill-detail-header">
            <span class="skill-detail-emoji">{{ selectedSkill.emoji }}</span>
            <span class="skill-detail-name">{{ selectedSkill.name }}</span>
          </div>
          <div class="skill-detail-desc">{{ selectedSkill.description }}</div>
          <div v-if="selectedSkill.requires && selectedSkill.requires.length" class="skill-detail-requires">
            <span class="skill-detail-requires-label">{{ $t('views.applicationWorkflow.nodes.skillNode.skillRequires') }}:</span>
            <el-tag
              v-for="req in selectedSkill.requires"
              :key="req"
              size="small"
              type="info"
              class="ml-4"
            >{{ req }}</el-tag>
          </div>
        </div>

        <!-- 执行环境选择 -->
        <el-form-item class="mt-12">
          <template #label>
            <div class="form-label">
              <span>{{ $t('views.applicationWorkflow.nodes.skillNode.sandboxMode') }}</span>
            </div>
          </template>
          <el-radio-group v-model="execMode" class="w-full">
            <el-radio-button value="auto">
              Auto
              <el-tag
                v-if="sandboxStatus"
                :type="sandboxStatus.mode === 'docker' ? 'success' : 'warning'"
                size="small"
                effect="light"
                class="ml-4"
              >{{ sandboxStatus.mode === 'docker' ? 'Docker' : 'Local' }}</el-tag>
            </el-radio-button>
            <el-radio-button value="docker">
              {{ $t('views.applicationWorkflow.nodes.skillNode.dockerSandbox') }}
            </el-radio-button>
            <el-radio-button value="local">
              {{ $t('views.applicationWorkflow.nodes.skillNode.localExecution') }}
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <!-- 超时覆盖 -->
        <el-form-item class="mt-12">
          <template #label>
            <div class="form-label">
              <span>{{ $t('views.applicationWorkflow.nodes.skillNode.timeoutOverride') }}</span>
            </div>
          </template>
          <el-input-number
            v-model="sandboxTimeout"
            :min="5"
            :max="120"
            :step="5"
            size="default"
            controls-position="right"
          />
        </el-form-item>

        <!-- 作为结果返回 -->
        <el-form-item class="mt-12" @click.prevent>
          <template #label>
            <div class="flex align-center">
              <div class="mr-4 form-label">
                <span>{{ $t('views.applicationWorkflow.nodes.aiChatNode.returnContent.label') }}</span>
              </div>
              <el-tooltip effect="dark" placement="right" popper-class="max-w-200">
                <template #content>
                  {{ $t('views.applicationWorkflow.nodes.skillNode.returnContentTip') }}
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
import { set, groupBy } from 'lodash'
import NodeContainer from '@/workflow/common/NodeContainer.vue'
import { ref, computed, onMounted } from 'vue'
import { Loading, MagicStick, ArrowRight, ArrowLeft } from '@element-plus/icons-vue'
const ArrowRightIcon = ArrowRight
import { get } from '@/request/index'
import useStore from '@/stores'
import { isLastNode } from '@/workflow/common/data'

const { model } = useStore()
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
  model_id: '',
  tool_model_id: '',
  judge_model_id: '',
  skill_id: '',
  is_result: false,
  mode: 'single',
  max_iterations: 5,
  enabled_skills: [] as string[],
  sandbox_config: { timeout: 30 },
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

const currentMode = computed({
  get: () => form_data.value.mode || 'single',
  set: (val: string) => {
    set(form_data.value, 'mode', val)
  },
})

const maxIterations = computed({
  get: () => form_data.value.max_iterations ?? 5,
  set: (val: number) => {
    set(form_data.value, 'max_iterations', val)
  },
})

const sandboxTimeout = computed({
  get: () => {
    return form_data.value.sandbox_config?.timeout ?? 30
  },
  set: (val: number) => {
    if (!form_data.value.sandbox_config) {
      set(form_data.value, 'sandbox_config', { timeout: val, exec_mode: 'auto' })
    } else {
      set(form_data.value.sandbox_config, 'timeout', val)
    }
  },
})

const execMode = computed({
  get: () => {
    return form_data.value.sandbox_config?.exec_mode ?? 'auto'
  },
  set: (val: string) => {
    if (!form_data.value.sandbox_config) {
      set(form_data.value, 'sandbox_config', { timeout: 30, exec_mode: val })
    } else {
      set(form_data.value.sandbox_config, 'exec_mode', val)
    }
  },
})

const modelOptions = ref<any>(null)

function getSelectModel() {
  model.asyncGetSelectModel({ model_type: 'LLM' }).then((res: any) => {
    modelOptions.value = groupBy(res?.data, 'provider')
  })
}

const model_change = (_model_id?: string) => {
  // 模型切换时不需要额外操作
}

const skillList = ref<any[]>([])
const loading = ref(false)
const skillsExpanded = ref(false)

// 分页
const PAGE_SIZE = 6
const skillPage = ref(0)
const totalPages = computed(() => Math.max(1, Math.ceil(skillList.value.length / PAGE_SIZE)))
const pagedSkillList = computed(() => {
  const start = skillPage.value * PAGE_SIZE
  return skillList.value.slice(start, start + PAGE_SIZE)
})

const selectedSkill = computed(() => {
  const id = form_data.value.skill_id
  if (!id) return null
  return skillList.value.find((s) => s.id === id) || null
})

// --- Agent 模式技能选择逻辑 ---
const enabledSkillIds = computed(() => {
  return form_data.value.enabled_skills || []
})

const enabledSkillCount = computed(() => {
  const ids = enabledSkillIds.value
  // 空列表 = 全选
  if (!ids || ids.length === 0) return skillList.value.length
  return ids.length
})

function isSkillEnabled(skillId: string): boolean {
  const ids = enabledSkillIds.value
  // 空列表 = 全部启用
  if (!ids || ids.length === 0) return true
  return ids.includes(skillId)
}

function toggleSkill(skillId: string) {
  const ids = [...(enabledSkillIds.value || [])]

  // 如果当前是空列表（全选状态），先初始化为全部 ID
  if (ids.length === 0) {
    const allIds = skillList.value.map((s) => s.id).filter((id) => id !== skillId)
    set(form_data.value, 'enabled_skills', allIds)
    return
  }

  const idx = ids.indexOf(skillId)
  if (idx >= 0) {
    ids.splice(idx, 1)
  } else {
    ids.push(skillId)
  }

  // 如果选中数量等于全部，清空列表（代表全选）
  if (ids.length >= skillList.value.length) {
    set(form_data.value, 'enabled_skills', [])
  } else {
    set(form_data.value, 'enabled_skills', ids)
  }
}

function toggleSkillValue(skillId: string, val: boolean) {
  const ids = [...(enabledSkillIds.value || [])]

  if (ids.length === 0) {
    // 当前全选，取消一个
    if (!val) {
      const allIds = skillList.value.map((s) => s.id).filter((id) => id !== skillId)
      set(form_data.value, 'enabled_skills', allIds)
    }
    return
  }

  if (val && !ids.includes(skillId)) {
    ids.push(skillId)
  } else if (!val) {
    const idx = ids.indexOf(skillId)
    if (idx >= 0) ids.splice(idx, 1)
  }

  if (ids.length >= skillList.value.length) {
    set(form_data.value, 'enabled_skills', [])
  } else {
    set(form_data.value, 'enabled_skills', ids)
  }
}

function selectAllSkills() {
  set(form_data.value, 'enabled_skills', [])
}

function deselectAllSkills() {
  set(form_data.value, 'enabled_skills', ['__none__'])
}

async function loadSkills() {
  loading.value = true
  try {
    const res = await get('/skills/list')
    skillList.value = res.data || []
  } catch (e) {
    console.error('Failed to load skills:', e)
    skillList.value = []
  } finally {
    loading.value = false
  }
}

const sandboxStatus = ref<any>(null)

async function loadSandboxStatus() {
  try {
    const res = await get('/skills/sandbox-status')
    sandboxStatus.value = res.data || null
  } catch (e) {
    console.error('Failed to load sandbox status:', e)
    sandboxStatus.value = null
  }
}

const formRef = ref()
const validate = () => {
  if (!form_data.value.model_id) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: 'AI 模型必选',
    })
  }
  // 单工具模式下才要求选择技能
  if (currentMode.value === 'single' && !form_data.value.skill_id) {
    return Promise.reject({
      node: props.nodeModel,
      errMessage: '请选择一个技能',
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
  // 兼容旧数据
  if (!props.nodeModel.properties.node_data?.mode) {
    set(props.nodeModel.properties.node_data, 'mode', 'single')
  }
  if (typeof props.nodeModel.properties.node_data?.max_iterations === 'undefined') {
    set(props.nodeModel.properties.node_data, 'max_iterations', 5)
  }
  if (!Array.isArray(props.nodeModel.properties.node_data?.enabled_skills)) {
    set(props.nodeModel.properties.node_data, 'enabled_skills', [])
  }
  set(props.nodeModel, 'validate', validate)
  getSelectModel()
  loadSkills()
  loadSandboxStatus()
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
.skill-loading {
  text-align: center;
  padding: 20px;
  color: #909399;
}
.skill-option {
  display: flex;
  align-items: center;
  padding: 4px 0;
}
.skill-option-emoji {
  font-size: 18px;
  margin-right: 8px;
  flex-shrink: 0;
}
.skill-option-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.skill-option-name {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}
.skill-option-desc {
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.skill-detail {
  background: #f9f9fb;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 8px;
}
.skill-detail-header {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
}
.skill-detail-emoji {
  font-size: 20px;
  margin-right: 8px;
}
.skill-detail-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
.skill-detail-desc {
  font-size: 12px;
  color: #606266;
  margin-bottom: 6px;
}
.skill-detail-requires {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
}
.skill-detail-requires-label {
  font-size: 12px;
  color: #909399;
}
.mt-12 {
  margin-top: 12px;
}

/* Agent 模式 */
.agent-mode-section {
  margin-bottom: 4px;
}
.agent-mode-info {
  background: linear-gradient(135deg, #f0f5ff 0%, #e8f0fe 100%);
  border: 1px solid #d4e4fc;
  border-radius: 8px;
  padding: 12px;
}
.agent-mode-info-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  color: #409eff;
  margin-bottom: 6px;
}
.agent-mode-info-desc {
  font-size: 12px;
  color: #606266;
  line-height: 1.6;
}

/* Agent 技能选择区域 */
.agent-skills-section {
  background: #f9f9fb;
  border: 1px solid #e8e8ed;
  border-radius: 8px;
  overflow: hidden;
}
.agent-skills-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  cursor: pointer;
  user-select: none;
  &:hover {
    background: #f0f2f5;
  }
}
.agent-skills-header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.agent-skills-count {
  font-size: 12px;
  color: #409eff;
  font-weight: 600;
  background: #ecf5ff;
  padding: 1px 8px;
  border-radius: 10px;
}
.agent-skills-header-right {
  .el-icon {
    transition: transform 0.2s;
    color: #909399;
    &.is-rotated {
      transform: rotate(90deg);
    }
  }
}
.agent-skills-body {
  border-top: 1px solid #e8e8ed;
  padding: 8px 12px 12px;
}
.agent-skills-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 8px;
  font-size: 12px;
}
.agent-skills-list {
}
.agent-skill-item {
  display: flex;
  align-items: center;
  padding: 6px 8px;
  border-radius: 6px;
  cursor: pointer;
  gap: 8px;
  &:hover {
    background: #f0f2f5;
  }
}
.agent-skill-item-emoji {
  font-size: 16px;
  flex-shrink: 0;
}
.agent-skill-item-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}
.agent-skill-item-name {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}
.agent-skill-item-desc {
  font-size: 11px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.agent-skills-pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px solid #e8e8ed;
}
.agent-skills-page-info {
  font-size: 12px;
  color: #606266;
  min-width: 40px;
  text-align: center;
}
</style>
