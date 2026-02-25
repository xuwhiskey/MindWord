<template>
  <el-dialog
    :title="dialogTitle"
    v-model="dialogVisible"
    width="720"
    append-to-body
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <!-- 基本信息 -->
    <BaseForm
      ref="BaseFormRef"
      v-if="dialogVisible"
      :apiType="apiType"
      :knowledgeType="knowledgeType"
      :showWorkspaceSelect="false"
    />

    <template #footer>
      <span class="dialog-footer">
        <el-button @click.prevent="dialogVisible = false" :loading="loading">
          取消
        </el-button>
        <el-button type="primary" @click="submitHandle" :loading="loading">
          创建
        </el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, watch, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import BaseForm from '@/views/knowledge/component/BaseForm.vue'
import { MsgSuccess, MsgAlert } from '@/utils/message'
import { t } from '@/locales'
import useStore from "@/stores"
import KnowledgeApi from '@/api/knowledge/knowledge'

const emit = defineEmits(['refresh'])

const { user } = useStore()
const router = useRouter()
const route = useRoute()

const apiType = computed(() => {
  if (route.path.includes('shared')) {
    return 'systemShare'
  } else if (route.path.includes('resource-management')) {
    return 'systemManage'
  } else {
    return 'workspace'
  }
})

const BaseFormRef = ref()
const loading = ref(false)
const dialogVisible = ref<boolean>(false)
const currentFolder = ref<any>(null)
const knowledgeType = ref<string>('GENERAL')

const dialogTitle = computed(() => {
  if (knowledgeType.value === 'WEB') {
    return '创建网页知识库'
  } else {
    return '创建通用知识库'
  }
})

watch(dialogVisible, (bool) => {
  if (!bool) {
    currentFolder.value = null
  }
})

const open = (folder: string, type: string = 'GENERAL') => {
  currentFolder.value = folder
  knowledgeType.value = type
  dialogVisible.value = true
}

const submitHandle = async () => {
  console.log('🔍 开始提交知识库创建请求...')
  console.log('🔍 BaseFormRef:', BaseFormRef.value)
  console.log('🔍 表单验证状态:', await BaseFormRef.value?.validate())
  
  if (await BaseFormRef.value?.validate()) {
    const obj = {
      folder_id: currentFolder.value?.id || 'default',
      type: knowledgeType.value === 'WEB' ? 1 : 0, // 0: GENERAL, 1: WEB
      scope: 'WORKSPACE',
      ...BaseFormRef.value.form,
      // 创建知识库直接使用当前所在工作区，不允许前端切换/覆盖
      workspace_id: user.getWorkspaceId() || 'default',
    }
    
    console.log('🔍 创建知识库请求数据:', obj)
    console.log('🔍 当前用户信息:', {
      workspaceId: user.getWorkspaceId(),
      currentFolder: currentFolder.value
    })
    console.log('🔍 表单数据:', BaseFormRef.value.form)
    
    try {
      loading.value = true
      console.log('🔍 设置loading状态为true')
      
      let res: any
      
      if (knowledgeType.value === 'WEB') {
        // 创建网页知识库
        console.log('🔍 调用创建网页知识库API...')
        res = await KnowledgeApi.postWebKnowledge(obj, loading)
      } else {
        // 创建通用知识库
        console.log('🔍 调用创建通用知识库API...')
        console.log('🔍 API路径:', `knowledge/workspace/${user.getWorkspaceId()}/knowledge/base`)
        res = await KnowledgeApi.postKnowledge(obj, loading)
      }
      
      console.log('✅ 创建知识库成功:', res)
      
      await user.profile()
      console.log('✅ 知识库创建成功:', res)
      console.log('✅ 返回的知识库数据:', res.data)
      MsgSuccess('创建成功')

      console.log('🔄 准备发送refresh事件...')
      emit('refresh')
      console.log('✅ refresh事件已发送')

      router.push({
        path: `/knowledge/${res.data.id}/${currentFolder.value.id || 'default'}/document`,
      })

      dialogVisible.value = false
    } catch (error: any) {
      console.error('❌ 创建知识库失败:', error)
      console.error('❌ 错误详情:', {
        message: error?.message,
        response: error?.response,
        status: error?.response?.status,
        data: error?.response?.data,
        stack: error?.stack
      })
      MsgAlert('创建失败', 'error')
    } finally {
      loading.value = false
      console.log('🔍 设置loading状态为false')
    }
  } else {
    console.log('❌ 表单验证失败')
    return false
  }
}

defineExpose({ open })
</script>

<style lang="scss" scoped></style>
