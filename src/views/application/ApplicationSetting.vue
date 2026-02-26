<template>
  <div class="model-page-wrapper gemini-theme">
    <div class="gemini-header">
      <div class="header-left">
        <h2 class="page-title">{{ $t('common.setting') }}</h2>
      </div>
      <div class="header-right">
        <el-button
          @click="submit(applicationFormRef)"
          :disabled="loading"
          class="custom-btn"
        >
          {{ $t('common.save') }}
        </el-button>
        <el-button
          type="primary"
          @click="publish(applicationFormRef)"
          :disabled="loading"
          class="custom-btn"
        >
          {{ $t('views.application.operation.publish') }}
        </el-button>
      </div>
    </div>

    <div class="setting-grid" v-loading="loading">
      <div class="left-panel">
        <el-scrollbar>
          <el-form
            hide-required-asterisk
            ref="applicationFormRef"
            :model="applicationForm"
            :rules="rules"
            label-position="top"
            require-asterisk-position="right"
            class="setting-form"
          >
            <!-- Tab: 应用信息 -->
            <template v-if="currentTab === 'appInfo'">
              <div class="section-card">
                <div class="card-title">
                  <span class="section-icon">📄</span>
                  {{ $t('views.application.appInfoHeader') }}
                </div>

                <el-form-item prop="name">
                  <template #label>
                    <div class="flex-between">
                      <span>
                        {{ $t('views.application.form.appName.label') }}
                        <span class="color-danger">*</span>
                      </span>
                    </div>
                  </template>
                  <el-input
                    v-model="applicationForm.name"
                    maxlength="64"
                    :placeholder="$t('views.application.form.appName.placeholder')"
                    show-word-limit
                    size="large"
                    @blur="applicationForm.name = applicationForm.name?.trim()"
                  />
                </el-form-item>

                <el-form-item :label="$t('views.application.form.appDescription.label')">
                  <el-input
                    v-model="applicationForm.desc"
                    type="textarea"
                    :placeholder="$t('views.application.form.appDescription.placeholder')"
                    :rows="3"
                    maxlength="256"
                    show-word-limit
                    class="custom-textarea"
                  />
                </el-form-item>
              </div>

              <div class="section-card">
                <div class="card-title">
                  <span class="section-icon">🤖</span>
                  {{ $t('views.application.form.aiModel.label') }}

                  <el-button
                    type="primary"
                    link
                    class="ml-auto"
                    @click="openAIParamSettingDialog"
                    :disabled="!applicationForm.model_id"
                  >
                    <el-icon class="mr-4"><Setting /></el-icon>
                    {{ $t('common.paramSetting') }}
                  </el-button>
                </div>

                <el-form-item>
                  <ModelSelect
                    v-model="applicationForm.model_id"
                    :placeholder="$t('views.application.form.aiModel.placeholder')"
                    :options="modelOptions"
                    @change="model_change"
                    @submitModel="getSelectModel"
                    showFooter
                    :model-type="'LLM'"
                    class="w-full"
                  ></ModelSelect>
                </el-form-item>

                <el-form-item :label="$t('views.application.form.roleSettings.label')">
                  <MdEditorMagnify
                    :title="$t('views.application.form.roleSettings.label')"
                    v-model="applicationForm.model_setting.system"
                    style="height: 120px"
                    @submitDialog="submitSystemDialog"
                    :placeholder="$t('views.application.form.roleSettings.placeholder')"
                    class="custom-md-editor"
                  />
                </el-form-item>

                <el-form-item
                  :label="$t('views.application.form.historyRecord.label')"
                  @click.prevent
                >
                  <el-input-number
                    v-model="applicationForm.dialogue_number"
                    :min="0"
                    :value-on-clear="0"
                    controls-position="right"
                    class="w-full"
                    :step="1"
                    :step-strictly="true"
                    size="large"
                  />
                </el-form-item>
              </div>
            </template>

            <!-- Tab: 提示词设置 -->
            <template v-if="currentTab === 'prompt'">
              <div class="section-card">
                <div class="card-title">
                  <span class="section-icon">💡</span>
                  提示词编排
                </div>

                <el-form-item
                  prop="model_setting.no_references_prompt"
                  :rules="{
                    required: applicationForm.model_id,
                    message: $t('views.application.form.prompt.requiredMessage'),
                    trigger: 'blur',
                  }"
                >
                  <template #label>
                    <div class="flex align-center">
                      <span class="mr-4">
                        {{ $t('views.application.form.prompt.label') + $t('views.application.form.prompt.noReferences') }}
                      </span>
                      <el-tooltip
                        effect="dark"
                        :content="$t('views.application.form.prompt.noReferencesTooltip', { question: '{question}' })"
                        placement="right"
                        popper-class="max-w-350"
                      >
                        <AppIcon iconName="app-warning" class="app-warning-icon info-icon"></AppIcon>
                      </el-tooltip>
                      <span class="color-danger ml-4" v-if="applicationForm.model_id">*</span>
                    </div>
                  </template>

                  <MdEditorMagnify
                    :title="$t('views.application.form.prompt.label') + $t('views.application.form.prompt.noReferences')"
                    v-model="applicationForm.model_setting.no_references_prompt"
                    style="height: 120px"
                    @submitDialog="submitNoReferencesPromptDialog"
                    placeholder="{question}"
                    class="custom-md-editor"
                  />
                </el-form-item>

                <el-form-item
                  prop="model_setting.prompt"
                  :rules="{
                    required: applicationForm.model_id,
                    message: $t('views.application.form.prompt.requiredMessage'),
                    trigger: 'blur',
                  }"
                >
                  <template #label>
                    <div class="flex align-center">
                      <span class="mr-4">
                        {{ $t('views.application.form.prompt.label') }}
                        {{ $t('views.application.form.prompt.references') }}
                      </span>
                      <el-tooltip
                        effect="dark"
                        :content="$t('views.application.form.prompt.referencesTooltip', { data: '{data}', question: '{question}' })"
                        popper-class="max-w-350"
                        placement="right"
                      >
                        <AppIcon iconName="app-warning" class="app-warning-icon info-icon"></AppIcon>
                      </el-tooltip>
                      <span class="color-danger ml-4" v-if="applicationForm.model_id">*</span>
                    </div>
                  </template>

                  <MdEditorMagnify
                    :title="$t('views.application.form.prompt.label') + $t('views.application.form.prompt.references')"
                    v-model="applicationForm.model_setting.prompt"
                    style="height: 150px"
                    @submitDialog="submitPromptDialog"
                    :placeholder="defaultPrompt"
                    class="custom-md-editor"
                  />
                </el-form-item>
              </div>

              <div class="section-card">
                <div class="card-title">
                  <span class="section-icon">⚙️</span>
                  开场白设置
                </div>

                <el-form-item :label="$t('views.application.form.prologue')">
                  <MdEditorMagnify
                    :title="$t('views.application.form.prologue')"
                    v-model="applicationForm.prologue"
                    style="height: 150px"
                    @submitDialog="submitPrologueDialog"
                    class="custom-md-editor"
                  />
                </el-form-item>
              </div>
            </template>

            <!-- Tab: 关联知识库 -->
            <template v-if="currentTab === 'knowledge'">
              <div class="section-card" v-if="!isWorkFlow(applicationForm.type)">
                <div class="card-title">
                  <span class="section-icon">📚</span>
                  {{ $t('views.application.form.relatedKnowledge.label') }}

                  <div class="ml-auto flex gap-8">
                    <el-button type="primary" link @click="openParamSettingDialog">
                      <AppIcon iconName="app-operation" class="mr-4"></AppIcon>
                      {{ $t('common.paramSetting') }}
                    </el-button>
                    <el-button type="primary" link @click="openKnowledgeDialog">
                      <el-icon class="mr-4"><Plus /></el-icon>
                      {{ $t('common.add') }}
                    </el-button>
                  </div>
                </div>

                <div class="knowledge-list-wrapper">
                  <el-text type="info" v-if="applicationForm.knowledge_id_list?.length === 0">
                    {{ $t('views.application.form.relatedKnowledge.placeholder') }}
                  </el-text>

                  <div v-else class="knowledge-grid">
                    <div
                      v-for="(item, index) in applicationForm.knowledge_id_list"
                      :key="index"
                      class="gemini-action-card mini"
                    >
                      <div class="card-icon-wrapper">
                        <KnowledgeIcon
                          :type="relatedObject(knowledgeList, item, 'id')?.type"
                        />
                      </div>
                      <div class="action-info">
                        <div
                          class="title ellipsis"
                          :title="relatedObject(knowledgeList, item, 'id')?.name"
                        >
                          {{ relatedObject(knowledgeList, item, 'id')?.name }}
                        </div>
                      </div>
                      <div class="close-btn" @click="removeKnowledge(item)">
                        <el-icon><Close /></el-icon>
                      </div>
                    </div>
                  </div>
                </div>

                <div class="knowledge-test-wrapper mt-16">
                  <div class="test-header">
                    <div class="flex align-center">
                      <span class="label mr-4">知识库测试</span>
                      <el-text type="info" size="small" style="color: #8F959E;">测试检索和提示词效果</el-text>
                    </div>
                    <el-tag size="small" effect="plain" round class="bg-transparent text-gray">调试模式</el-tag>
                  </div>

                  <div class="test-console">
                    <div class="params-bar">
                      <div class="param-tag">相似度: {{ applicationForm.knowledge_setting?.similarity || 0.6 }}</div>
                      <div class="param-tag">Top N: {{ applicationForm.knowledge_setting?.top_n || 5 }}</div>
                      <div class="param-tag">模式: {{ applicationForm.knowledge_setting?.search_mode || 'embedding' }}</div>
                      <div class="param-tag">状态: {{ applicationForm.knowledge_id_list?.length || 0 }} 个关联</div>
                    </div>

                    <div class="input-area">
                      <el-input
                        v-model="testQuestion"
                        placeholder="请输入测试问题..."
                        type="textarea"
                        :rows="2"
                        class="console-input"
                      />
                      <div class="action-row">
                        <el-button
                          type="primary"
                          size="small"
                          @click="testKnowledgeSearch"
                          :loading="testLoading"
                          :disabled="!testQuestion || !applicationForm.knowledge_id_list?.length"
                        >
                          <el-icon class="mr-4"><Search /></el-icon>检索测试
                        </el-button>
                        <el-button
                          type="success"
                          size="small"
                          @click="testPromptWithKnowledge"
                          :loading="promptTestLoading"
                          :disabled="!testQuestion || !testResults.length"
                        >
                          <el-icon class="mr-4"><ChatDotRound /></el-icon>效果测试
                        </el-button>
                      </div>
                    </div>

                    <div v-if="testResults.length" class="console-output">
                      <div class="output-label">
                        检索结果 ({{ testResults.length }})
                        <span class="text-green ml-4">成功</span>
                      </div>
                      <div class="result-items">
                        <div v-for="(result, index) in testResults" :key="index" class="result-item">
                          <div class="res-head">
                            <span class="idx">#{{ index + 1 }}</span>
                            <span class="score">{{ (result.similarity * 100).toFixed(1) }}%</span>
                            <span class="source">{{ result.document_name || '未知文档' }}</span>
                          </div>
                          <div class="res-title">{{ result.title || '无标题' }}</div>
                          <div class="res-body">{{ result.content }}</div>
                        </div>
                      </div>
                    </div>

                    <div v-if="promptTestResult" class="console-output mt-12">
                      <div class="output-label">提示词生成预览</div>
                      <div class="ai-res-box">
                        <div class="res-label">AI 回答:</div>
                        <div class="res-body">{{ promptTestResult.response }}</div>

                        <div class="res-label mt-8">实际发送 Prompt:</div>
                        <div class="res-prompt-preview">
                          {{ promptTestResult.prompt }}
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </el-form>
        </el-scrollbar>
      </div>

      <div class="right-panel">
        <div class="preview-card">
          <div class="preview-header">
            <span class="dot"></span>
            {{ $t('views.application.appTest') }}
          </div>
          <div class="chat-wrapper">
            <AiChat
              :applicationDetails="applicationForm"
              :type="'debug-ai-chat'"
              :key="(applicationForm as any).id + JSON.stringify(applicationForm.knowledge_setting)"
            ></AiChat>
          </div>
        </div>
      </div>
    </div>

    <AIModeParamSettingDialog ref="AIModeParamSettingDialogRef" @refresh="refreshForm" />
    <ParamSettingDialog ref="ParamSettingDialogRef" @refresh="refreshParam" />
    <AddKnowledgeDialog
      ref="AddKnowledgeDialogRef"
      @addData="addKnowledge"
      :data="knowledgeList"
      :loading="knowledgeLoading"
    />
  </div>
</template>

<script setup lang="ts">
// --------------------------------------------------------
// 以下脚本内容与您原始代码完全一致，未做任何删减或修改
// --------------------------------------------------------
import { reactive, ref, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { groupBy } from 'lodash'
import AIModeParamSettingDialog from './component/AIModeParamSettingDialog.vue'
import ParamSettingDialog from './component/ParamSettingDialog.vue'
import AddKnowledgeDialog from './component/AddKnowledgeDialog.vue'
import type { FormInstance, FormRules } from 'element-plus'
import type { ApplicationFormType } from '@/api/type/application'
import { relatedObject } from '@/utils/array'
import { isWorkFlow } from '@/utils/application'
import { MsgSuccess, MsgWarning } from '@/utils/message'
import useStore from '@/stores'
import { t } from '@/locales'
import permissionMap from '@/permission'
import ApplicationAPI from '@/api/application/application'
import { EditionConst } from '@/utils/permission/data'
import { hasPermission } from '@/utils/permission/index'
import { ElMessage } from 'element-plus'
import { Search, ChatDotRound, Setting, Plus, Close } from '@element-plus/icons-vue'
const route = useRoute()

const apiType = computed<'workspace'>(() => {
  return 'workspace'
})
const permissionPrecise = computed(() => {
  return permissionMap['application'][apiType.value]
})

const { knowledge, model, application } = useStore()

const {
  params: { id },
} = route as any

const getRouteId = (): string => {
  if (Array.isArray(route.params.id)) {
    return route.params.id[0]
  }
  return route.params.id as string
}

const defaultPrompt = t('views.application.form.prompt.defaultPrompt', {
  data: '{data}',
  question: '{question}',
})

const optimizationPrompt =
  t('views.application.dialog.defaultPrompt1', {
    question: '{question}',
  }) +
  '<data></data>' +
  t('views.application.dialog.defaultPrompt2')

const AIModeParamSettingDialogRef = ref<InstanceType<typeof AIModeParamSettingDialog>>()
const ParamSettingDialogRef = ref<InstanceType<typeof ParamSettingDialog>>()

const currentTab = computed(() => {
  if (route.name === 'AppSettingPrompt') return 'prompt'
  if (route.name === 'AppSettingKnowledge') return 'knowledge'
  return 'appInfo'
})

const applicationFormRef = ref<FormInstance>()
const AddKnowledgeDialogRef = ref()

const loading = ref(false)
const knowledgeLoading = ref(false)

const testQuestion = ref('')
const testLoading = ref(false)
const promptTestLoading = ref(false)
const testResults = ref<any[]>([])
const promptTestResult = ref<any>(null)

const applicationForm = ref<ApplicationFormType>({
  name: '',
  desc: '',
  model_id: '',
  dialogue_number: 1,
  prologue: t('views.application.form.defaultPrologue'),
  knowledge_id_list: [],
  knowledge_setting: {
    top_n: 3,
    similarity: 0.6,
    max_paragraph_char_number: 5000,
    search_mode: 'embedding',
    no_references_setting: {
      status: 'ai_questioning',
      value: '{question}',
    },
  },
  model_setting: {
    prompt: defaultPrompt,
    system: t('views.application.form.roleSettings.placeholder'),
    no_references_prompt: '{question}',
    reasoning_content_enable: false,
  },
  model_params_setting: {},
  problem_optimization: false,
  problem_optimization_prompt: optimizationPrompt,
  tts_type: 'BROWSER',
  tts_autoplay: false,
  type: 'SIMPLE',
})
const themeDetail = ref({})

const rules = reactive<FormRules<ApplicationFormType>>({
  name: [
    {
      required: true,
      message: t('views.application.form.appName.placeholder'),
      trigger: 'blur',
    },
  ],
})
const modelOptions = ref<any>(null)
const knowledgeList = ref<Array<any>>([])

function submitPrologueDialog(val: string) {
  applicationForm.value.prologue = val
}
function submitPromptDialog(val: string) {
  applicationForm.value.model_setting.prompt = val
}
function submitNoReferencesPromptDialog(val: string) {
  applicationForm.value.model_setting.no_references_prompt = val
}
function submitSystemDialog(val: string) {
  applicationForm.value.model_setting.system = val
}
const publish = (formEl: FormInstance | undefined) => {
  if (!formEl) return
  formEl.validate().then(() => {
    return ApplicationAPI.putApplication(getRouteId(), applicationForm.value, loading)
      .then((ok) => {
        return ApplicationAPI.publish(getRouteId(), {}, loading)
      })
      .then((res) => {
        MsgSuccess(t('views.application.tip.publishSuccess'))
      })
  })
}
const submit = async (formEl: FormInstance | undefined) => {
  if (!formEl) return
  await formEl.validate((valid, fields) => {
    if (valid) {
      application.asyncPutApplication(getRouteId(), applicationForm.value, loading).then((res) => {
        MsgSuccess(t('common.saveSuccess'))
      }).catch((error) => {
        console.error('❌ 应用保存失败:', error)
      })
    }
  })
}
const model_change = (model_id?: string) => {
  applicationForm.value.model_id = model_id
  if (model_id) {
    AIModeParamSettingDialogRef.value?.reset_default(model_id, getRouteId())
  } else {
    refreshForm({})
  }
}
const openAIParamSettingDialog = () => {
  if (applicationForm.value.model_id) {
    AIModeParamSettingDialogRef.value?.open(
      applicationForm.value.model_id,
      id,
      applicationForm.value.model_params_setting,
    )
  }
}

const openParamSettingDialog = () => {
  ParamSettingDialogRef.value?.open(applicationForm.value)
}

function refreshParam(data: any) {
  applicationForm.value = { ...applicationForm.value, ...data }
}

function refreshForm(data: any) {
  applicationForm.value.model_params_setting = data
}

async function removeKnowledge(id: any) {
  try {
    console.log('🔍 移除知识库关联:', id)
    
    if (applicationForm.value.knowledge_id_list) {
      applicationForm.value.knowledge_id_list.splice(
        applicationForm.value.knowledge_id_list.indexOf(id),
        1,
      )
      
      // 同时从knowledgeList中移除
      const index = knowledgeList.value.findIndex(item => item.id === id)
      if (index > -1) {
        knowledgeList.value.splice(index, 1)
      }
      
      // 保存到后端
      const updateData = {
        knowledge_id_list: applicationForm.value.knowledge_id_list,
        knowledge_list: knowledgeList.value
      }
      
      console.log('🔍 保存移除后的知识库关联到后端:', updateData)
      
      // 使用正确的应用ID调用API
      const response = await application.asyncPutApplication(getRouteId(), updateData)
      
      if (response) {
        console.log('✅ 知识库关联移除保存成功')
        ElMessage.success('知识库关联移除成功')
        
        // 重新获取应用详情，确保数据同步
        await getDetail()
      } else {
        console.error('❌ 知识库关联移除保存失败:', response)
        ElMessage.error('知识库关联移除保存失败')
      }
    }
  } catch (error) {
    console.error('❌ 移除知识库关联时出错:', error)
    ElMessage.error('移除知识库关联失败')
  }
}

async function addKnowledge(val: Array<any>) {
  try {
    console.log('🔍 添加知识库关联:', val)
    
    // 更新本地状态
    knowledgeList.value = val
    applicationForm.value.knowledge_id_list = val.map((item) => item.id)
    
    // 保存到后端
    const updateData = {
      knowledge_id_list: applicationForm.value.knowledge_id_list,
      knowledge_list: val
    }
    
    console.log('🔍 保存知识库关联到后端:', updateData)
    
    // 调用API保存应用设置，使用正确的应用ID
    const response = await application.asyncPutApplication(getRouteId(), updateData)
    
    if (response) {
      console.log('✅ 知识库关联保存成功')
      ElMessage.success('知识库关联保存成功')
      
      // 重新获取应用详情，确保数据同步
      await getDetail()
    } else {
      console.error('❌ 知识库关联保存失败:', response)
      ElMessage.error('知识库关联保存失败')
    }
  } catch (error) {
    console.error('❌ 保存知识库关联时出错:', error)
    ElMessage.error('保存知识库关联失败')
  }
}

function openKnowledgeDialog() {
  AddKnowledgeDialogRef.value.open(applicationForm.value.knowledge_id_list)
}

async function testKnowledgeSearch() {
  console.log('🔍 开始测试知识库检索...')
  console.log('🔍 测试问题:', testQuestion.value)
  console.log('🔍 应用表单数据:', applicationForm.value)
  console.log('🔍 知识库ID列表:', applicationForm.value.knowledge_id_list)
  console.log('🔍 知识库列表:', knowledgeList.value)
  
  if (!testQuestion.value.trim()) {
    ElMessage.warning('请输入测试问题')
    return
  }
  
  if (!applicationForm.value.knowledge_id_list?.length) {
    ElMessage.warning('应用未关联任何知识库，请先添加知识库关联')
    return
  }

  testLoading.value = true
  testResults.value = []
  
  try {
    // 获取应用设置中的知识库配置参数
    const knowledgeSettings = applicationForm.value.knowledge_setting || {}
    const searchParams = {
      similarity: knowledgeSettings.similarity || 0.6,
      top_number: knowledgeSettings.top_n || 5,
      search_mode: knowledgeSettings.search_mode || 'embedding',
      max_paragraph_char_number: knowledgeSettings.max_paragraph_char_number || 5000
    }
    
    console.log('🔍 使用应用设置的知识库参数:', {
      knowledgeIds: applicationForm.value.knowledge_id_list,
      searchParams,
      fullKnowledgeSettings: knowledgeSettings
    })
    
    // 使用知识库检索服务
    const { createKnowledgeSearchService } = await import('@/utils/knowledge-search')
    const searchService = createKnowledgeSearchService(applicationForm.value.knowledge_id_list)
    
    console.log('🔍 知识库检索服务创建成功，开始检索...')
    
    const results = await searchService.searchMultipleKnowledge(
      testQuestion.value,
      searchParams,
      testLoading
    )
    
    testResults.value = results
    console.log('✅ 知识库检索测试完成:', {
      results,
      usedParams: searchParams,
      question: testQuestion.value,
      totalResults: results.length
    })
    
    if (results.length > 0) {
      ElMessage.success(`知识库检索成功，找到 ${results.length} 条相关结果`)
    } else {
      ElMessage.warning('知识库检索完成，但未找到相关结果，请尝试调整检索参数或问题描述')
    }
  } catch (error) {
    console.error('❌ 知识库检索测试失败:', error)
    ElMessage.error('知识库检索测试失败')
  } finally {
    testLoading.value = false
  }
}

async function testPromptWithKnowledge() {
  if (!testQuestion.value.trim() || !testResults.value.length) {
    return
  }

  promptTestLoading.value = true
  promptTestResult.value = null
  
  try {
    // 格式化检索结果为引用文本
    const { createKnowledgeSearchService } = await import('@/utils/knowledge-search')
    const searchService = createKnowledgeSearchService()
    const references = searchService.formatResultsAsReferences(testResults.value)
    
    // 构建实际发送的提示词
    const actualPrompt = applicationForm.value.model_setting.prompt
      .replace('{data}', references)
      .replace('{question}', testQuestion.value)
    
    // 这里可以调用AI模型进行测试，暂时模拟结果
    const mockResponse = `基于检索到的知识库内容，我来回答您的问题：${testQuestion.value}\n\n${references}\n\n这是一个测试回答，实际使用时将调用真实的AI模型。`
    
    promptTestResult.value = {
      prompt: actualPrompt,
      response: mockResponse
    }
    
    console.log('✅ 提示词测试完成:', promptTestResult.value)
  } catch (error) {
    console.error('❌ 提示词测试失败:', error)
    ElMessage.error('提示词测试失败')
  } finally {
    promptTestLoading.value = false
  }
}

function getDetail() {
  application.asyncGetApplicationDetail(id, loading).then((res: any) => {
    console.log('🔍 应用详情数据:', res.data)
    applicationForm.value = res.data
    // 确保模型ID正确映射
    applicationForm.value.model_id = res.data.model_id || res.data.model
    applicationForm.value.tts_type = res.data.tts_type || 'BROWSER'
    applicationForm.value.tts_autoplay = res.data.tts_autoplay || false
    knowledgeList.value = res.data.knowledge_list
    applicationForm.value.model_setting.no_references_prompt =
      res.data.model_setting?.no_references_prompt || '{question}'

    console.log('🔍 处理后的应用表单数据:', applicationForm.value)

    // 企业版和专业版
    if (hasPermission([EditionConst.IS_EE, EditionConst.IS_PE], 'OR')) {
      ApplicationAPI.getApplicationSetting(id).then((ok) => {
        applicationForm.value = { ...applicationForm.value, ...ok.data }
      })
    }
  })
}

function getSelectModel() {
  loading.value = true
  model
    .asyncGetSelectModel({ model_type: 'LLM' })
    .then((res: any) => {
      modelOptions.value = groupBy(res?.data, 'provider')
      loading.value = false
    })
    .catch((error) => {
      console.error('❌ 获取AI模型列表失败:', error)
      loading.value = false
    })
}

onMounted(() => {
  getSelectModel()
  getDetail()
})
</script>

<style lang="scss" scoped>
// 1. 基础变量
$bg-color: #F8F9FA;
$primary-purple: #9C27B0;
$text-main: #1F2329;
$text-sub: #646A73;
$radius-md: 12px;
$radius-lg: 20px;
$shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.03);
$border-light: rgba(0,0,0,0.04);

// 2. Mixin 定义 (置顶防止报错)
@mixin text-ellipsis($lines) {
  display: -webkit-box;
  -webkit-line-clamp: $lines;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

// 3. 样式正文
.model-page-wrapper {
  background: $bg-color;
  height: 100%;
  width: 100%;
  box-sizing: border-box;
  padding: 0 24px;
  
  // 头部样式
  .gemini-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 24px 0;
    
    .page-title {
      font-size: 24px;
      font-weight: 700;
      color: $text-main;
      margin: 0;
    }
    
    .custom-btn {
      border-radius: 10px;
      padding: 10px 20px;
      font-weight: 600;
      height: 40px;
    }
  }

  // 布局栅格
  .setting-grid {
    display: grid;
    grid-template-columns: 1fr 480px;
    gap: 24px;
    height: calc(100vh - 130px);
    overflow: hidden;

    .left-panel {
      height: 100%;
      overflow: hidden;

      :deep(.el-scrollbar__view) {
        padding-bottom: 40px; // 底部留白
      }
    }

    .right-panel {
      height: 100%;
      padding-bottom: 0;
      overflow: hidden;

      .preview-card {
        background: #fff;
        border-radius: $radius-lg;
        height: 100%;
        min-height: 0; // 允许在flex容器中正确收缩
        display: flex;
        flex-direction: column;
        box-shadow: $shadow-sm;
        border: 1px solid $border-light;
        overflow: hidden;

        .preview-header {
          padding: 16px 20px;
          border-bottom: 1px solid #F2F4F7;
          font-weight: 600;
          display: flex;
          align-items: center;
          gap: 8px;
          flex-shrink: 0;
          color: $text-main;

          .dot {
            width: 8px;
            height: 8px;
            background: #4CAF50;
            border-radius: 50%;
            box-shadow: 0 0 0 2px rgba(76, 175, 80, 0.2);
          }
        }

        .chat-wrapper {
          flex: 1;
          min-height: 0; // 关键: 允许flex子元素正确收缩
          background: #F8F9FA; // 聊天背景略灰
          overflow: auto;
          position: relative;
        }
      }
    }
  }

  // 通用卡片样式
  .section-card {
    background: #FFF;
    border-radius: $radius-lg;
    padding: 24px;
    margin-bottom: 24px;
    box-shadow: $shadow-sm;
    border: 1px solid $border-light;

    .card-title {
      font-size: 16px;
      font-weight: 700;
      color: $text-main;
      margin-bottom: 20px;
      display: flex;
      align-items: center;
      gap: 10px;
      
      .section-icon {
        font-size: 18px;
        background: #F3E5F5;
        width: 32px;
        height: 32px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 8px;
      }
    }
  }
}

// 知识库列表样式
.knowledge-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;

  .gemini-action-card {
    display: flex;
    align-items: center;
    padding: 10px;
    background: #F8F9FA;
    border-radius: $radius-md;
    border: 1px solid transparent;
    transition: all 0.3s;
    position: relative;

    .card-icon-wrapper {
      margin-right: 10px;
      font-size: 18px;
      display: flex;
      align-items: center;
    }
    
    .action-info {
      flex: 1;
      overflow: hidden;
      .title { font-size: 13px; font-weight: 600; color: $text-main; }
    }

    .close-btn {
      opacity: 0;
      color: #999;
      cursor: pointer;
      padding: 4px;
      &:hover { color: #F56C6C; background: rgba(245,108,108,0.1); border-radius: 4px; }
    }

    &:hover {
      background: #FFF;
      box-shadow: 0 4px 12px rgba(0,0,0,0.08);
      .close-btn { opacity: 1; }
    }
  }
}

// 知识库测试台样式 (Console Style)
.knowledge-test-wrapper {
  background: #2B2D31; // 深色背景
  border-radius: $radius-md;
  overflow: hidden;
  color: #CFD3DC;

  .test-header {
    background: #363940;
    padding: 10px 16px;
    font-size: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .test-console {
    padding: 16px;

    .params-bar {
      display: flex;
      gap: 8px;
      margin-bottom: 12px;
      flex-wrap: wrap;
      
      .param-tag {
        background: rgba(255,255,255,0.1);
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 11px;
        font-family: monospace;
      }
    }

    .input-area {
      margin-bottom: 16px;
      .console-input {
        :deep(.el-textarea__inner) {
          background: #1F2329;
          border: 1px solid #4B4D55;
          color: #FFF;
          box-shadow: none;
          &:focus { border-color: $primary-purple; }
        }
      }
      .action-row {
        margin-top: 8px;
        display: flex;
        justify-content: flex-end;
        gap: 8px;
      }
    }

    .console-output {
      border-top: 1px solid rgba(255,255,255,0.1);
      padding-top: 12px;
      
      .output-label {
        font-size: 11px;
        color: #8F959E;
        margin-bottom: 8px;
        text-transform: uppercase;
        display: flex;
        align-items: center;
      }

      .result-items {
        display: flex;
        flex-direction: column;
        gap: 8px;
        max-height: 200px;
        overflow-y: auto;

        .result-item {
          background: rgba(255,255,255,0.05);
          padding: 8px;
          border-radius: 6px;
          font-size: 12px;
          
          .res-head {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 4px;
            .idx { color: #8F959E; }
            .score { color: #67C23A; font-weight: bold; }
            .source { background: rgba(255,255,255,0.1); padding: 1px 6px; border-radius: 4px; font-size: 10px; }
          }
          .res-title { font-weight: bold; margin-bottom: 4px; color: #E0E0E0; }
          .res-body { opacity: 0.8; line-height: 1.4; @include text-ellipsis(2); }
        }
      }
      
      .ai-res-box {
        background: rgba(156, 39, 176, 0.1);
        border: 1px solid rgba(156, 39, 176, 0.3);
        padding: 10px;
        border-radius: 6px;
        font-size: 12px;
        .res-label { color: #E1BEE7; font-weight: bold; margin-bottom: 4px; }
        .res-body { color: #FFF; margin-bottom: 8px; line-height: 1.5; }
        .res-prompt-preview { 
            font-size: 11px; 
            color: #AAA; 
            background: rgba(0,0,0,0.2);
            padding: 8px;
            border-radius: 4px;
            font-family: monospace;
            white-space: pre-wrap;
        }
      }
    }
  }
}

// 辅助样式
.flex-between { display: flex; justify-content: space-between; align-items: center; width: 100%; }
.flex-row-center { display: flex; align-items: center; }
.info-icon { color: #999; cursor: pointer; &:hover { color: $primary-purple; } }
.custom-textarea { :deep(.el-textarea__inner) { border-radius: 8px; padding: 12px; } }
.custom-md-editor { border: 1px solid #DCDFE6; border-radius: 8px; overflow: hidden; }
.text-green { color: #67C23A; }
.text-gray { color: #909399; }
.bg-transparent { background: transparent; border-color: #606266; }
</style>