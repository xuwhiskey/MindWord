<template>
  <el-dialog
    class="gemini-dialog param-setting-dialog"
    align-center
    :title="$t('common.paramSetting')"
    v-model="dialogVisible"
    width="600px"
    append-to-body
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <div class="dialog-body-padding">
      <el-scrollbar max-height="65vh">
        <el-form 
          label-position="top" 
          ref="paramFormRef" 
          :model="form" 
          v-loading="loading" 
          class="custom-form gemini-form"
          hide-required-asterisk
        >
          <el-form-item :label="$t('views.application.dialog.selectSearchMode')" class="mb-24">
            <div class="search-mode-grid">
              <div 
                v-for="mode in ['embedding', 'keywords', 'blend']" 
                :key="mode"
                class="gemini-card mode-card"
                :class="{ active: form.knowledge_setting.search_mode === mode }"
                @click="changeMode(mode)"
              >
                <div class="card-content">
                  <div class="title-row">
                    <span class="title">
                      {{ $t(`views.application.dialog.${mode === 'embedding' ? 'vectorSearch' : mode === 'keywords' ? 'fullTextSearch' : 'hybridSearch'}`) }}
                    </span>
                    <el-icon v-if="form.knowledge_setting.search_mode === mode" class="check-icon"><Check /></el-icon>
                  </div>
                  <div class="desc">
                    {{ $t(`views.application.dialog.${mode === 'embedding' ? 'vectorSearchTooltip' : mode === 'keywords' ? 'fullTextSearchTooltip' : 'hybridSearchTooltip'}`) }}
                  </div>
                </div>
              </div>
            </div>
          </el-form-item>

          <div class="split-row">
            <el-form-item class="flex-1 mr-16">
              <template #label>
                <div class="flex-row-center">
                  <span class="mr-4">{{ $t('views.application.dialog.similarityThreshold') }}</span>
                  <el-tooltip effect="dark" :content="$t('views.application.dialog.similarityTooltip')" placement="top">
                    <el-icon class="info-icon"><InfoFilled /></el-icon>
                  </el-tooltip>
                </div>
              </template>
              <el-input-number
                v-model="form.knowledge_setting.similarity"
                :min="0"
                :max="form.knowledge_setting.search_mode === 'blend' ? 2 : 1"
                :precision="3"
                :step="0.1"
                controls-position="right"
                class="w-full gemini-input-number"
              />
            </el-form-item>

            <el-form-item :label="$t('views.application.dialog.topReferences')" class="flex-1">
              <el-input-number
                v-model="form.knowledge_setting.top_n"
                :min="1"
                :max="10000"
                controls-position="right"
                class="w-full gemini-input-number"
              />
            </el-form-item>
          </div>

          <el-form-item :label="$t('views.application.dialog.maxCharacters')" class="mb-24 w-full">
            <div class="slider-wrapper">
              <el-slider
                v-model="form.knowledge_setting.max_paragraph_char_number"
                show-input
                :show-input-controls="false"
                :min="500"
                :max="100000"
                class="gemini-slider"
              />
            </div>
          </el-form-item>

          <el-divider class="gemini-divider" />

          <el-form-item v-if="!isWorkflowType" :label="$t('views.application.dialog.noReferencesAction')" class="mb-24">
            <el-radio-group v-model="form.knowledge_setting.no_references_setting.status" class="vertical-radio-group w-full">
              <div class="radio-option-item">
                <el-radio value="ai_questioning">
                  {{ $t('views.application.dialog.continueQuestioning') }}
                </el-radio>
              </div>

              <div class="radio-option-item">
                <el-radio value="designated_answer">
                  {{ $t('views.application.dialog.provideAnswer') }}
                </el-radio>
                
                <transition name="el-zoom-in-top">
                  <div 
                    v-show="form.knowledge_setting.no_references_setting.status === 'designated_answer'" 
                    class="indent-content"
                  >
                     <el-input
                        v-model="noReferencesform.designated_answer"
                        :rows="3"
                        type="textarea"
                        maxlength="2048"
                        show-word-limit
                        :placeholder="defaultValue['designated_answer']"
                        class="gemini-textarea w-full"
                      />
                  </div>
                </transition>
              </div>
            </el-radio-group>
          </el-form-item>

          <el-form-item v-if="!isWorkflowType" class="mb-0">
            <template #label>
              <div class="flex-row-between w-full">
                <span>{{ $t('views.application.form.problemOptimization.label') }}</span>
                <el-switch 
                  v-model="form.problem_optimization" 
                  style="--el-switch-on-color: #0b57d0;"
                />
              </div>
            </template>
            <transition name="el-zoom-in-top">
              <div v-if="form.problem_optimization" class="mt-8 w-full">
                  <el-input
                  v-model="form.problem_optimization_prompt"
                  :rows="4"
                  type="textarea"
                  maxlength="2048"
                  show-word-limit
                  :placeholder="defaultPrompt"
                  class="gemini-textarea w-full"
                />
              </div>
            </transition>
          </el-form-item>
        </el-form>
      </el-scrollbar>
    </div>

    <template #footer>
      <div class="dialog-footer-content">
        <el-button @click.prevent="dialogVisible = false" class="gemini-btn text-btn" text>{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" @click="submit(noReferencesformRef)" :loading="loading" class="gemini-btn primary-btn" round>
          {{ $t('common.save') }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, reactive } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import { isWorkFlow } from '@/utils/application'
import { t } from '@/locales'
import { cloneDeep } from 'lodash'
import { Check, InfoFilled } from '@element-plus/icons-vue'

const emit = defineEmits(['refresh'])
const paramFormRef = ref()
const noReferencesformRef = ref()

const defaultValue = {
  ai_questioning: '{question}',
  // @ts-ignore
  designated_answer: t('views.application.dialog.designated_answer'),
}

const defaultPrompt =
  t('views.application.dialog.defaultPrompt1', {
    question: '{question}',
  }) +
  '<data></data>' +
  t('views.application.dialog.defaultPrompt2')

const form = ref<any>({
  knowledge_setting: {
    search_mode: 'embedding',
    top_n: 3,
    similarity: 0.6,
    max_paragraph_char_number: 5000,
    no_references_setting: {
      status: 'ai_questioning',
      value: '{question}',
    },
  },
  problem_optimization: false,
  problem_optimization_prompt: defaultPrompt,
})

const noReferencesform = ref<any>({
  ai_questioning: defaultValue['ai_questioning'],
  designated_answer: defaultValue['designated_answer'],
})

const dialogVisible = ref<boolean>(false)
const loading = ref(false)
const isWorkflowType = ref(false)

watch(dialogVisible, (bool) => {
  if (!bool) {
    noReferencesform.value = {
      ai_questioning: defaultValue['ai_questioning'],
      designated_answer: defaultValue['designated_answer'],
    }
  }
})

const open = (data: any, type?: string) => {
  isWorkflowType.value = isWorkFlow(type)
  form.value = {
    knowledge_setting: cloneDeep(data.knowledge_setting),
    problem_optimization: data.problem_optimization,
    problem_optimization_prompt: data.problem_optimization_prompt,
  }
  if (!isWorkflowType.value) {
    noReferencesform.value[form.value.knowledge_setting.no_references_setting.status] =
      form.value.knowledge_setting.no_references_setting.value
  }
  dialogVisible.value = true
}

const submit = async (formEl: FormInstance | undefined) => {
  if (isWorkflowType.value) {
    delete form.value['no_references_setting']
    emit('refresh', form.value)
    dialogVisible.value = false
  } else {
    form.value.knowledge_setting.no_references_setting.value =
      noReferencesform.value[form.value.knowledge_setting.no_references_setting.status]
    emit('refresh', form.value)
    dialogVisible.value = false
  }
}

function changeHandle(val: string) {
  if (val === 'keywords') {
    form.value.knowledge_setting.similarity = 0
  } else {
    form.value.knowledge_setting.similarity = 0.6
  }
}

const changeMode = (mode: string) => {
  form.value.knowledge_setting.search_mode = mode
  changeHandle(mode)
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
// Gemini 风格变量
$gemini-primary: #0b57d0;
$gemini-surface: #f0f4f9;
$gemini-surface-bright: #ffffff;
$text-main: #1f1f1f;
$text-sub: #444746;
$border-radius-lg: 24px;
$border-radius-md: 12px;
$border-radius-sm: 8px;

.gemini-dialog {
  border-radius: $border-radius-lg;
  overflow: hidden;
  box-shadow: 0 24px 48px rgba(0, 0, 0, 0.18);

  :deep(.el-dialog__header) {
    padding: 24px 24px 16px;
    margin: 0;
    .el-dialog__title { 
      font-weight: 500; 
      font-size: 22px; 
      color: $text-main;
    }
  }
  :deep(.el-dialog__body) { padding: 0 !important; }
  :deep(.el-dialog__footer) { padding: 16px 24px 24px; margin: 0; }
}

.dialog-body-padding {
  padding: 0 24px;
}

// 布局工具类
.split-row {
  display: flex;
  justify-content: space-between;
  width: 100%;
  margin-bottom: 24px;
  .flex-1 { flex: 1; }
  .mr-16 { margin-right: 16px; }
}
.flex-row-center { display: flex; align-items: center; }
.flex-row-between { display: flex; justify-content: space-between; align-items: center; }

// 表单基础样式
.gemini-form {
  padding-top: 8px;
  
  :deep(.el-form-item__label) { 
    font-weight: 500; 
    color: $text-sub; 
    font-size: 14px;
    margin-bottom: 8px;
    line-height: 1.2;
  }
}

// 搜索模式卡片
.search-mode-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
  width: 100%;

  .gemini-card {
    background: $gemini-surface;
    border-radius: $border-radius-md;
    padding: 16px;
    cursor: pointer;
    transition: background 0.2s, color 0.2s;
    border: 1px solid transparent;

    .title-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 4px;
      .title { font-weight: 500; color: $text-main; }
      .check-icon { color: $gemini-primary; font-weight: bold; }
    }
    .desc { font-size: 12px; color: $text-sub; line-height: 1.5; }

    &:hover { background: darken($gemini-surface, 3%); }
    &.active { 
      background: #d3e3fd; 
      .title, .desc { color: #041e49; }
    }
  }
}

// 输入框 (Gemini Filled Style)
:deep(.gemini-input-number) {
  width: 100%;
  .el-input__wrapper {
    box-shadow: none !important;
    background-color: $gemini-surface;
    border-radius: $border-radius-sm;
    padding-left: 12px;
    border-bottom: 1px solid transparent;
    &:hover { background-color: darken($gemini-surface, 2%); }
    &.is-focus { 
      background-color: $gemini-surface-bright;
      box-shadow: 0 2px 0 $gemini-primary !important;
    }
  }
  .el-input-number__decrease, .el-input-number__increase {
    background: transparent;
    border: none;
    &:hover { color: $gemini-primary; }
  }
}

// 文本域样式
:deep(.gemini-textarea .el-textarea__inner) {
  box-shadow: none;
  background-color: $gemini-surface;
  border-radius: $border-radius-sm;
  padding: 12px;
  border-bottom: 2px solid transparent;
  transition: all 0.2s;
  
  &:focus {
    background-color: $gemini-surface-bright;
    border-bottom-color: $gemini-primary;
  }
}

// ================= 修复核心：滑动条宽度 =================
.slider-wrapper {
  width: 100%;
  padding-right: 2px; /* 稍微留一点余量 */
  box-sizing: border-box;
}

:deep(.gemini-slider) {
  width: 100%; /* 强制占满容器 */
  
  --el-slider-main-bg-color: #{$gemini-primary};
  --el-slider-runway-bg-color: #{$gemini-surface};
  
  .el-slider__bar { height: 4px; border-radius: 2px; }
  .el-slider__runway { 
    height: 4px; 
    border-radius: 2px; 
    margin: 16px 0; /* 增加上下 Margin 确保高度足够 */
  }
  .el-slider__button {
    width: 16px; height: 16px;
    border: none;
    background: $gemini-primary;
    box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    &:hover { transform: scale(1.1); }
  }
  
  // 修复带输入框的 Slider 布局挤压问题
  .el-slider__input {
    width: 90px;
  }
  .el-input-number.is-without-controls .el-input__wrapper {
      background-color: $gemini-surface;
      box-shadow: none;
      border-radius: 8px;
  }
}

// 修复：无引用操作排版
.vertical-radio-group {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  
  .radio-option-item {
    width: 100%;
    margin-bottom: 12px;
    &:last-child { margin-bottom: 0; }
  }
  
  .indent-content {
    margin-top: 8px;
    margin-left: 24px;
    width: calc(100% - 24px);
  }
}

.gemini-divider {
  margin: 24px 0;
  border-color: #e0e3e9;
}

.info-icon { 
  color: $text-sub; 
  cursor: pointer; 
  margin-left: 4px; 
  font-size: 14px;
}

// ================= 修复核心：底部按钮对齐 =================
.dialog-footer-content {
  display: flex;
  justify-content: flex-end;
  align-items: center; // 关键：垂直居中
  width: 100%;
  gap: 8px;
  
  .gemini-btn {
    font-weight: 500;
    height: 40px;
    border: none;
    padding: 0 24px;
    display: flex; 
    align-items: center; 
    justify-content: center;
    
    &.text-btn {
      color: $gemini-primary;
      &:hover { background-color: rgba($gemini-primary, 0.08); }
    }
    &.primary-btn {
      background: $gemini-primary;
      &:hover { box-shadow: 0 1px 3px 1px rgba(0,0,0,0.15); opacity: 0.9; }
    }
  }
}
</style>