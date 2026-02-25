<template>
  <div class="p-16-24">
    <h2 class="mb-16">{{ $t('common.setting') }}</h2>
    <el-card style="--el-card-padding: 0">
      <div class="knowledge-setting main-calc-height">
        <el-scrollbar>
          <div class="p-24" v-loading="loading">
            <h4 class="title-decoration-1 mb-16">{{ $t('common.info') }}</h4>
            <BaseForm ref="BaseFormRef" :data="detail" :apiType="apiType" />

            <el-form
              v-if="detail?.type !== 0"
              ref="webFormRef"
              :rules="rules"
              :model="form"
              label-position="top"
              require-asterisk-position="right"
              class="mt-24"
            >
              <h4 class="title-decoration-1 mb-16">{{ $t('common.config') }}</h4>
              
              <template v-if="detail?.type === 1">
                <el-form-item :label="$t('views.knowledge.form.source_url.label')" prop="source_url">
                  <el-input v-model="form.source_url" :placeholder="$t('views.knowledge.form.source_url.placeholder')" />
                </el-form-item>
                <el-form-item :label="$t('views.knowledge.form.selector.label')">
                  <el-input v-model="form.selector" :placeholder="$t('views.knowledge.form.selector.placeholder')" />
                </el-form-item>
              </template>

              <template v-if="detail?.type === 2">
                <el-form-item label="App ID" prop="app_id">
                  <el-input v-model="form.app_id" :placeholder="$t('views.application.applicationAccess.larkSetting.appIdPlaceholder')" />
                </el-form-item>
                <el-form-item label="App Secret" prop="app_secret">
                  <el-input v-model="form.app_secret" type="password" show-password :placeholder="$t('views.application.applicationAccess.larkSetting.appSecretPlaceholder')" />
                </el-form-item>
                <el-form-item label="Folder Token" prop="folder_token">
                  <el-input v-model="form.folder_token" :placeholder="$t('views.application.applicationAccess.larkSetting.folderTokenPlaceholder')" />
                </el-form-item>
              </template>
            </el-form>

            <div class="text-right mt-32">
              <el-button
                v-if="!route.path.includes('share/') && permissionPrecise.edit(id)"
                type="primary"
                @click="submit"
              >
                {{ $t('common.save') }}
              </el-button>
            </div>
          </div>
        </el-scrollbar>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive, computed } from 'vue'
import { useRoute } from 'vue-router'
import BaseForm from '@/views/knowledge/component/BaseForm.vue'
import { MsgSuccess, MsgConfirm } from '@/utils/message'
import { t } from '@/locales'
import permissionMap from '@/permission'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'

const route = useRoute()
const { params: { id }, query: { type } } = route as any

const apiType = computed(() => {
  if (route.path.includes('shared')) return 'systemShare'
  if (route.path.includes('resource-management') || type === 'systemManage') return 'systemManage'
  return 'workspace'
})

const permissionPrecise = computed(() => permissionMap['knowledge'][apiType.value])

const webFormRef = ref()
const BaseFormRef = ref()
const loading = ref(false)
const detail = ref<any>({})
const cloneModelId = ref('')

const form = ref<any>({
  source_url: '', selector: '', app_id: '', app_secret: '', folder_token: ''
})

const rules = reactive({
  source_url: [{ required: true, message: t('views.knowledge.form.source_url.requiredMessage'), trigger: 'blur' }],
  app_id: [{ required: true, message: t('views.application.applicationAccess.larkSetting.appIdPlaceholder'), trigger: 'blur' }],
  app_secret: [{ required: true, message: t('views.application.applicationAccess.larkSetting.appSecretPlaceholder'), trigger: 'blur' }],
  folder_token: [{ required: true, message: t('views.application.applicationAccess.larkSetting.folderTokenPlaceholder'), trigger: 'blur' }]
})

async function submit() {
  const isBaseValid = await BaseFormRef.value?.validate()
  if (!isBaseValid) return

  const saveAction = async () => {
    const isSpecialType = detail.value.type === 1 || detail.value.type === 2
    if (isSpecialType) {
      const isValid = await webFormRef.value.validate()
      if (!isValid) return
    }

    const payload = {
      ...BaseFormRef.value.form,
      ...(isSpecialType ? { meta: form.value } : {})
    }

    const api = loadSharedApi({ type: 'knowledge', systemType: apiType.value })
    const isLark = detail.value.type === 2

    const performSave = async () => {
      isLark ? await api.putLarkKnowledge(id, payload, loading) : await api.putKnowledge(id, payload, loading)
      if (cloneModelId.value !== BaseFormRef.value.form.embedding_model_id) {
        await api.putReEmbeddingKnowledge(id)
      }
      MsgSuccess(t('common.saveSuccess'))
    }

    // 模型变更检测
    if (cloneModelId.value !== BaseFormRef.value.form.embedding_model_id) {
      MsgConfirm(t('common.tip'), t('views.knowledge.tip.updateModeMessage'), {
        confirmButtonText: t('views.knowledge.setting.vectorization')
      }).then(performSave).catch(() => {})
    } else {
      await performSave()
    }
  }

  saveAction()
}

function getDetail() {
  loadSharedApi({ type: 'knowledge', systemType: apiType.value })
    .getKnowledgeDetail(id, loading)
    .then((res: any) => {
      detail.value = res.data
      cloneModelId.value = res.data?.embedding_model_id
      if (detail.value?.type === 1 || detail.value?.type === 2) {
        form.value = { ...form.value, ...res.data.meta }
      }
    })
}

onMounted(getDetail)
</script>

<style lang="scss" scoped>
.knowledge-setting {
  width: 70%;
  margin: 0 auto;
}
</style>