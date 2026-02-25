<template>
  <el-form
    ref="FormRef"
    :model="form"
    :rules="rules"
    label-position="top"
    require-asterisk-position="right"
    v-loading="loading"
  >
    <el-form-item label="知识库名称" prop="name">
      <el-input
        v-model="form.name"
        placeholder="请输入知识库名称"
        maxlength="64"
        show-word-limit
        @blur="form.name = form.name.trim()"
      />
    </el-form-item>
    <el-form-item label="知识库描述" prop="desc">
      <el-input
        v-model="form.desc"
        type="textarea"
        placeholder="请输入知识库描述"
        maxlength="256"
        show-word-limit
        :autosize="{ minRows: 3 }"
        @blur="form.desc = form.desc.trim()"
      />
    </el-form-item>
    <el-form-item
      v-if="showWorkspaceSelect"
      label="工作区"
      prop="workspace_id"
    >
      <el-select
        v-model="form.workspace_id"
        placeholder="请选择工作区"
        style="width: 100%"
        @change="handleWorkspaceChange"
      >
        <el-option
          v-for="workspace in workspaceOptions"
          :key="workspace.id"
          :label="workspace.name"
          :value="workspace.id"
        >
          <span>{{ workspace.name }}</span>
          <span class="ml-2 text-gray-500">({{ workspace.workspace_type === 'personal' ? '个人' : '共享' }})</span>
        </el-option>
      </el-select>
    </el-form-item>
    
    <el-form-item
      label="向量化模型"
      prop="embedding_model_id"
    >
      <el-select
        v-model="form.embedding_model_id"
        placeholder="请选择向量化模型"
        style="width: 100%"
        :disabled="modelOptions.length === 0"
      >
        <el-option
          v-for="model in modelOptions"
          :key="model.id"
          :label="model.name"
          :value="model.id"
        />
      </el-select>
      
      <!-- 当没有向量模型时的提示 -->
      <div v-if="modelOptions.length === 0" class="mt-2">
        <el-alert
          title="暂无可用的向量模型"
          description="请先在模型管理中配置向量模型，然后重新创建知识库"
          type="warning"
          :closable="false"
          show-icon
        >
          <template #default>
            <div class="mt-2">
              <el-button 
                type="primary" 
                size="small" 
                @click="goToModelManagement"
              >
                去配置向量模型
              </el-button>
            </div>
          </template>
        </el-alert>
      </div>
    </el-form-item>
    
    <!-- 网页知识库特有字段 -->
    <template v-if="knowledgeType === 'WEB'">
      <el-form-item label="网页地址" prop="source_url">
        <el-input
          v-model="form.source_url"
          placeholder="请输入网页地址"
          @blur="form.source_url = (form.source_url || '').trim()"
        />
      </el-form-item>
      <el-form-item label="选择器" prop="selector">
        <el-input
          v-model="form.selector"
          placeholder="请输入CSS选择器（可选）"
          @blur="form.selector = (form.selector || '').trim()"
        />
      </el-form-item>
    </template>
  </el-form>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import type { knowledgeData } from '@/api/type/knowledge'
import ModelApi from '@/api/model/model'
import WorkspaceApi from '@/api/workspace/workspace'
import useStore from '@/stores'

const props = withDefaults(defineProps<{
  apiType: 'systemShare' | 'workspace' | 'systemManage'
  knowledgeType?: string
  /** 是否显示“工作区”选择框；创建知识库时默认不需要选择，直接用当前工作区 */
  showWorkspaceSelect?: boolean
}>(), {
  showWorkspaceSelect: true,
})

const router = useRouter()
const { user } = useStore()
const showWorkspaceSelect = computed(() => props.showWorkspaceSelect !== false)

const form = ref<knowledgeData & { source_url?: string; selector?: string }>({
  name: '',
  desc: '',
  embedding_model_id: '', // 初始为空，等待从API获取
  source_url: '',
  selector: '',
})

const rules = reactive({
  name: [
    {
      required: true,
      message: '请输入知识库名称',
      trigger: 'blur',
    },
  ],
  desc: [
    {
      required: true,
      message: '请输入知识库描述',
      trigger: 'blur',
    },
  ],
  embedding_model_id: [
    {
      required: true, // 改为必填
      message: '请选择向量化模型',
      trigger: 'change',
      validator: (rule: any, value: any, callback: any) => {
        if (!value) {
          callback(new Error('请选择向量化模型'))
        } else if (modelOptions.value.length === 0) {
          callback(new Error('暂无可用的向量模型，请先配置向量模型'))
        } else {
          callback()
        }
      }
    },
  ],
  source_url: [
    {
      required: true,
      message: '请输入网页地址',
      trigger: 'blur',
    },
  ],
})

const FormRef = ref()
const loading = ref(false)
const modelOptions = ref<any[]>([])
const workspaceOptions = ref<any[]>([])

const knowledgeType = computed(() => props.knowledgeType || 'GENERAL')

// 获取工作区列表
const getWorkspaceList = async () => {
  try {
    console.log('🔍 开始获取工作区列表...')
    
    // 调用工作区API获取用户可访问的工作区列表
    const res = await WorkspaceApi.getWorkspaceListByUser()
    console.log('✅ 获取工作区列表成功:', res)
    
    if (res.data && Array.isArray(res.data)) {
      workspaceOptions.value = res.data
      console.log('📊 工作区选项:', workspaceOptions.value)
      
      // 如果当前没有选择工作区，默认选择第一个
      if (!form.value.workspace_id && workspaceOptions.value.length > 0) {
        form.value.workspace_id = workspaceOptions.value[0].id
      }
    } else {
      console.warn('⚠️ 工作区列表数据格式异常:', res)
      workspaceOptions.value = []
    }
    
  } catch (error) {
    console.error('❌ 获取工作区列表失败:', error)
    workspaceOptions.value = []
  }
}

// 获取模型列表
const getModelList = async () => {
  try {
    loading.value = true
    console.log('🔍 开始获取向量模型列表...')
    
    // 调用模型管理API获取向量模型列表
    const res = await ModelApi.getSelectModelList({ model_type: 'EMBEDDING' })
    console.log('✅ 获取向量模型列表成功:', res)
    
    if (res.data && Array.isArray(res.data)) {
      // 过滤出向量模型并格式化数据
      const embeddingModels = res.data.filter(model => 
        model.model_type === 'EMBEDDING' && model.status === 'SUCCESS'
      ).map(model => ({
        id: model.model_name, // 使用model_name作为id
        name: `${model.name} (${model.provider})`, // 显示名称包含提供者信息
        provider: model.provider,
        model_type: model.model_type,
        status: model.status
      }))
      
      if (embeddingModels.length > 0) {
        modelOptions.value = embeddingModels
        console.log('📊 格式化后的向量模型选项:', modelOptions.value)
        
        // 如果当前选择的模型不在列表中，重置为第一个可用模型
        if (!embeddingModels.find(m => m.id === form.value.embedding_model_id)) {
          form.value.embedding_model_id = embeddingModels[0].id
        }
      } else {
        // 没有可用的向量模型
        modelOptions.value = []
        form.value.embedding_model_id = ''
        console.warn('⚠️ 没有可用的向量模型')
      }
    } else {
      console.warn('⚠️ 模型列表数据格式异常:', res)
      modelOptions.value = []
      form.value.embedding_model_id = ''
    }
    
  } catch (error) {
    console.error('❌ 获取向量模型列表失败:', error)
    // 出错时清空选项并提示用户
    modelOptions.value = []
    form.value.embedding_model_id = ''
  } finally {
    loading.value = false
    console.log('🔍 向量模型列表获取完成，loading状态已重置')
  }
}

const validate = async () => {
  return await FormRef.value?.validate()
}

// 工作区变更处理
const handleWorkspaceChange = (workspaceId: string) => {
  console.log('🔍 工作区变更:', workspaceId)
  // 这里可以添加工作区变更后的逻辑，比如重新获取文件夹列表等
}

// 跳转到模型管理页面
const goToModelManagement = () => {
  router.push('/model')
}

onMounted(() => {
  // 创建知识库：工作区直接取当前工作区，不再让用户选择
  if (!showWorkspaceSelect.value) {
    ;(form.value as any).workspace_id = user.getWorkspaceId() || 'default'
  } else {
    getWorkspaceList()
  }
  getModelList()
})

defineExpose({ form, validate })
</script>

<style lang="scss" scoped></style>
