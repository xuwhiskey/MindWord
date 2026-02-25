<template>
  <el-dialog
    :title="
      isWorkFlow(applicationForm.type)
        ? $t('views.application.createWorkFlowApplication')
        : $t('views.application.createApplication')
    "
    v-model="dialogVisible"
    width="800"
    append-to-body
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <el-form
      ref="applicationFormRef"
      :model="applicationForm"
      :rules="rules"
      label-position="top"
      require-asterisk-position="right"
      @submit.prevent
    >
      <el-form-item :label="$t('views.application.form.appName.label')" prop="name">
        <el-input
          v-model="applicationForm.name"
          maxlength="64"
          :placeholder="$t('views.application.form.appName.placeholder')"
          show-word-limit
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
        />
      </el-form-item>

      <!-- 关联知识库（仅简单应用；高级编排由检索节点内配置） -->
      <el-form-item
        v-if="!isWorkFlow(applicationForm.type)"
        :label="$t('views.application.form.relatedKnowledgeBase')"
      >
        <template #label>
          <div class="flex-between">
            <span>{{ $t('views.application.form.relatedKnowledge.label') }}</span>
            <el-button type="primary" link @click="openKnowledgeDialog">
              <el-icon class="mr-4">
                <Plus />
              </el-icon>
              {{ $t('common.add') }}
            </el-button>
          </div>
        </template>
        <div class="w-full">
          <el-text type="info" v-if="applicationForm.knowledge_id_list?.length === 0"
            >{{ $t('views.application.form.relatedKnowledge.placeholder') }}
          </el-text>
          <el-row :gutter="12" v-else>
            <el-col
              :xs="24"
              :sm="24"
              :md="24"
              :lg="12"
              :xl="12"
              class="mb-8"
              v-for="(item, index) in applicationForm.knowledge_id_list"
              :key="index"
            >
              <el-card class="relate-knowledge-card border-r-6" shadow="never">
                <div class="flex-between">
                  <div class="flex-center" style="width: 80%">
                    <KnowledgeIcon
                      :type="relatedObject(knowledgeList, item, 'id')?.type"
                      class="mr-12"
                    />

                    <span
                      class="ellipsis cursor"
                      :title="relatedObject(knowledgeList, item, 'id')?.name"
                    >
                      {{ relatedObject(knowledgeList, item, 'id')?.name }}</span
                    >
                  </div>
                  <el-button text @click="removeKnowledge(item)">
                    <el-icon>
                      <Close />
                    </el-icon>
                  </el-button>
                </div>
              </el-card>
            </el-col>
          </el-row>
        </div>
      </el-form-item>

      <el-form-item
        :label="$t('views.document.upload.template')"
        v-if="applicationForm.type === 'WORK_FLOW'"
      >
        <div class="w-full">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-card
                class="template-radio-card cursor text-center flex-center"
                shadow="never"
                @click="selectedType('blank')"
                :class="appTemplate === 'blank' ? 'active' : ''"
              >
                <div class="flex-center p-24">
                  <el-icon class="mr-12"><Plus /></el-icon>
                  {{ $t('views.application.form.appTemplate.blankApp.title') }}
                </div>
              </el-card>
            </el-col>
            <el-col :span="12">
              <CardBox
                :title="$t('views.application.form.appTemplate.assistantApp.title')"
                :description="$t('views.application.form.appTemplate.assistantApp.description')"
                shadow="never"
                class="template-radio-card cursor"
                :class="appTemplate === 'assistant' ? 'active' : ''"
                @click="selectedType('assistant')"
              >
                <template #icon>
                  <LogoIcon height="32px" />
                </template>
                <template #subTitle>
                  <el-text class="color-secondary" size="small">
                    {{ $t('views.application.workflow') }}
                  </el-text>
                </template>
              </CardBox>
            </el-col>
          </el-row>
        </div>
      </el-form-item>
    </el-form>
    
    <!-- 添加知识库对话框 -->
    <AddKnowledgeDialog
      ref="AddKnowledgeDialogRef"
      @addData="addKnowledge"
      :data="knowledgeList"
      :loading="knowledgeLoading"
    />
    
    <template #footer>
      <span class="dialog-footer">
        <el-button @click.prevent="dialogVisible = false" :loading="loading">
          {{ $t('common.cancel') }}
        </el-button>
        <el-button type="primary" @click="submitHandle(applicationFormRef)" :loading="loading">
          {{ $t('common.create') }}
        </el-button>
      </span>
    </template>
  </el-dialog>
</template>
<script setup lang="ts">
import { ref, watch, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import type { ApplicationFormType } from '@/api/type/application'
import type { FormInstance, FormRules } from 'element-plus'
import applicationApi from '@/api/application/application'
import { MsgSuccess, MsgAlert, MsgError } from '@/utils/message'
import { isWorkFlow } from '@/utils/application'
import { baseNodes } from '@/workflow/common/data'
import { applicationTemplate } from '@/views/application/template'
import { t } from '@/locales'
import useStore from '@/stores'
import CardBox from '@/components/card-box/index.vue'
import LogoIcon from '@/components/logo/LogoIcon.vue'
import KnowledgeIcon from '@/components/knowledge-icon/index.vue'
import AddKnowledgeDialog from './AddKnowledgeDialog.vue'
import { Plus, Close } from '@element-plus/icons-vue'
import { relatedObject } from '@/utils/array'

const { user } = useStore()
const router = useRouter()
const emit = defineEmits(['refresh'])

// @ts-ignore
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

const workflowDefault = ref<any>({
  edges: [],
  nodes: baseNodes,
})
const appTemplate = ref('blank')

const applicationFormRef = ref()

const loading = ref(false)
const dialogVisible = ref<boolean>(false)
const knowledgeLoading = ref(false)
const knowledgeList = ref<Array<any>>([])
const AddKnowledgeDialogRef = ref()

const applicationForm = ref<ApplicationFormType>({
  name: '',
  desc: '',
  model_id: undefined,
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
  },
  model_params_setting: {},
  problem_optimization: false,
  problem_optimization_prompt: optimizationPrompt,
  tts_type: 'BROWSER',
  tts_autoplay: false,
  type: 'SIMPLE',
})

const rules = reactive<FormRules<ApplicationFormType>>({
  name: [
    {
      required: true,
      message: t('views.application.form.appName.placeholder'),
      trigger: 'blur',
    },
  ],
  model_id: [
    {
      required: false,
      message: t('views.application.form.aiModel.placeholder'),
      trigger: 'change',
    },
  ],
})

// 知识库相关函数
function openKnowledgeDialog() {
  console.log('🔍 尝试打开知识库对话框，组件引用:', AddKnowledgeDialogRef.value)
  if (AddKnowledgeDialogRef.value && typeof AddKnowledgeDialogRef.value.open === 'function') {
    try {
      AddKnowledgeDialogRef.value.open(applicationForm.value.knowledge_id_list)
    } catch (error) {
      console.error('❌ 打开知识库对话框失败:', error)
    }
  } else {
    console.error('❌ AddKnowledgeDialog 组件引用未找到或 open 方法不存在')
    console.log('🔍 组件引用详情:', {
      ref: AddKnowledgeDialogRef.value,
      hasOpen: AddKnowledgeDialogRef.value?.open,
      type: typeof AddKnowledgeDialogRef.value?.open
    })
  }
}

function addKnowledge(val: Array<any>) {
  knowledgeList.value = val
  applicationForm.value.knowledge_id_list = val.map((item) => item.id)
}

function removeKnowledge(id: any) {
  if (applicationForm.value.knowledge_id_list) {
    applicationForm.value.knowledge_id_list.splice(
      applicationForm.value.knowledge_id_list.indexOf(id),
      1,
    )
  }
}



watch(dialogVisible, (bool) => {
  if (!bool) {
    applicationForm.value = {
      name: '',
      desc: '',
      model_id: undefined,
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
      },
      model_params_setting: {},
      problem_optimization: false,
      problem_optimization_prompt: optimizationPrompt,
      tts_type: 'BROWSER',
      type: 'SIMPLE',
    }
    applicationFormRef.value?.clearValidate()
  }
})

const open = (type?: string) => {
  applicationForm.value.type = type || 'SIMPLE'
  dialogVisible.value = true
}

const submitHandle = async (formEl: FormInstance | undefined) => {
  if (!formEl) return
  await formEl.validate((valid) => {
    if (valid) {
      if (isWorkFlow(applicationForm.value.type)) {
        workflowDefault.value.nodes[0].properties.node_data.desc = applicationForm.value.desc
        workflowDefault.value.nodes[0].properties.node_data.name = applicationForm.value.name
        applicationForm.value['work_flow'] = workflowDefault.value
      }
      applicationApi
        .postApplication({ 
          ...applicationForm.value, 
          workspace_id: user.getWorkspaceId() || undefined
        }, loading)
        .then((res) => {
          return user.profile().then(() => {
            return res
          })
        })
        .then((res) => {
          MsgSuccess(t('common.createSuccess'))
          emit('refresh')
          if (isWorkFlow(applicationForm.value.type)) {
            // 根据当前路径决定跳转到哪个工作流页面
            const currentPath = router.currentRoute.value.path
            if (currentPath.startsWith('/admin/')) {
              router.push({ path: `/admin/application/${res.data.id}/workflow` })
            } else {
              router.push({ path: `/application/${res.data.id}/workflow` })
            }
          } else {
            // 修复路由跳转，确保路径正确
            const appType = applicationForm.value.type || 'SIMPLE'
            router.push({ path: `/application/${res.data.id}/${appType}/setting` })
          }
          dialogVisible.value = false
        })
        .catch((error) => {
          console.error('创建应用失败:', error)
          MsgError(t('common.createFailed'))
        })
    }
  })
}

function selectedType(type: string) {
  appTemplate.value = type
  workflowDefault.value = applicationTemplate[type]
}

defineExpose({ open })
</script>
<style lang="scss" scoped>
.template-radio-card {
  height: 130px !important;
  min-height: 130px !important;

  &.active {
    border-color: var(--el-color-primary);
  }
}
</style>
