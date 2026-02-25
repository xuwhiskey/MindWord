<template>
  <el-dialog
    :title="$t('views.application.copyApplication')"
    v-model="dialogVisible"
    width="650"
    append-to-body
    class="gemini-dialog copy-dialog"
    align-center
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <div class="dialog-body-padding">
      <el-form
        ref="applicationFormRef"
        :model="applicationForm"
        :rules="rules"
        label-position="top"
        require-asterisk-position="right"
        class="custom-form"
      >
        <el-form-item :label="$t('views.application.form.appName.label')" prop="name">
          <el-input
            v-model="applicationForm.name"
            maxlength="64"
            :placeholder="$t('views.application.form.appName.placeholder')"
            show-word-limit
            size="large"
          />
        </el-form-item>
        <el-form-item :label="$t('views.application.form.appDescription.label')">
          <el-input
            v-model="applicationForm.desc"
            type="textarea"
            :placeholder="$t('views.application.form.appDescription.placeholder')"
            :rows="4"
            maxlength="256"
            show-word-limit
            class="custom-textarea"
          />
        </el-form-item>
      </el-form>
    </div>
    
    <template #footer>
      <div class="dialog-footer-content">
        <el-button @click.prevent="dialogVisible = false" :loading="loading" class="cancel-btn">
          {{ $t('common.cancel') }}
        </el-button>
        <el-button type="primary" @click="submitHandle(applicationFormRef)" :loading="loading" class="confirm-btn">
          {{ $t('common.copy') }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { cloneDeep } from 'lodash'
import type { ApplicationFormType } from '@/api/type/application'
import type { FormInstance, FormRules } from 'element-plus'
import applicationApi from '@/api/application/application'
import { MsgSuccess, MsgAlert } from '@/utils/message'
import { isWorkFlow } from '@/utils/application'
import { t } from '@/locales'
import useStore from '@/stores'
import { ValidType, ValidCount } from '@/enums/common'

const router = useRouter()
const { common, user } = useStore()

// @ts-ignore
const defaultPrompt = t('views.application.form.prompt.defaultPrompt', {
  data: '{data}',
  question: '{question}',
})
const applicationFormRef = ref()

const loading = ref(false)
const dialogVisible = ref<boolean>(false)
// @ts-ignore
const applicationForm = ref<ApplicationFormType>({
  name: '',
  desc: '',
  model_id: '',
  dialogue_number: 0,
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
  },
  problem_optimization: false,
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
})

const currentFolder = ref('')

watch(dialogVisible, (bool) => {
  if (!bool) {
    applicationForm.value = {
      name: '',
      desc: '',
      model_id: '',
      dialogue_number: 0,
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
      },
      problem_optimization: false,
      type: 'SIMPLE',
    }
    applicationFormRef.value?.clearValidate()
  }
})

const open = (data: any, folder: string) => {
  currentFolder.value = folder
  const obj = cloneDeep(data)
  delete obj['id']
  obj['name'] = obj['name'] + ` ${t('common.copyTitle')}`
  applicationForm.value = obj
  dialogVisible.value = true
}

const submitHandle = async (formEl: FormInstance | undefined) => {
  if (!formEl) return
  await formEl.validate((valid) => {
    if (valid) {
      applicationApi
        .postApplication({ ...applicationForm.value, folder_id: currentFolder.value }, loading)
        .then((res) => {
          return user.profile().then(() => {
            return res
          })
        })
        .then((res) => {
          MsgSuccess(t('common.createSuccess'))
          if (isWorkFlow(applicationForm.value.type)) {
            router.push({ path: `/application/${res.data.id}/workflow` })
          } else {
            router.push({ path: `/application/${res.data.id}/${res.data.type}/setting` })
          }
          dialogVisible.value = false
        })
    }
  })
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
$primary-purple: #9C27B0;
$border-color: #EBEEF5;

.gemini-dialog {
  border-radius: 16px;
  overflow: hidden;

  :deep(.el-dialog__header) {
    padding: 20px 24px;
    margin: 0;
    border-bottom: 1px solid $border-color;
    .el-dialog__title {
      font-weight: 600;
      font-size: 16px;
    }
  }
  :deep(.el-dialog__body) {
    padding: 0 !important;
  }
  :deep(.el-dialog__footer) {
    padding: 0;
    margin: 0;
    border-top: 1px solid $border-color;
  }
}

.dialog-body-padding {
  padding: 24px 32px;
}
.custom-form {
  :deep(.el-form-item__label) {
    font-weight: 500;
    color: #1F2329;
  }
  
  .custom-textarea {
    :deep(.el-textarea__inner) {
      border-radius: 8px;
      padding: 12px;
    }
  }
}
.dialog-footer-content {
  padding: 16px 24px;
  text-align: right;
  background: #FAFAFA;
  
  .cancel-btn { border-radius: 8px; }
  .confirm-btn { 
    border-radius: 8px; 
    background: $primary-purple; 
    border-color: $primary-purple;
  }
}
</style>