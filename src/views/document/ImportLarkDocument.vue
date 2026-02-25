<template>
  <div class="import-lark-document p-12-24">
    <div class="flex align-center mb-16">
      <el-button @click="router.go(-1)" type="text" style="margin-left: -4px">
        <el-icon><ArrowLeft /></el-icon>
        返回
      </el-button>
      <h3 style="display: inline-block">导入飞书文档</h3>
    </div>
    
    <el-card style="--el-card-padding: 0">
      <div class="import-document__main flex" v-loading="loading">
        <div class="import-document__component main-calc-height">
          <el-scrollbar>
            <template v-if="active === 0">
              <div class="import-component p-24">
                <!-- 飞书文档选择 -->
                <LarkDocumentSelector ref="LarkDocumentSelectorRef" />
              </div>
            </template>
            <template v-else-if="active === 1">
              <SetRules ref="SetRulesRef" :files="[]" />
            </template>
            <template v-else-if="active === 2">
              <ResultSuccess :data="successInfo" />
            </template>
          </el-scrollbar>
        </div>
      </div>
    </el-card>
    
    <div class="import-document__footer text-right border-t" v-if="active !== 2">
      <el-button @click="router.go(-1)" :disabled="SetRulesRef?.loading || loading">
        取消
      </el-button>
      <el-button @click="prev" v-if="active === 1" :disabled="SetRulesRef?.loading || loading">
        上一步
      </el-button>
      <el-button
        @click="next"
        type="primary"
        v-if="active === 0"
        :disabled="SetRulesRef?.loading || loading"
      >
        下一步
      </el-button>
      <el-button
        @click="submit"
        type="primary"
        v-if="active === 1"
        :disabled="SetRulesRef?.loading || loading"
      >
        导入
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import SetRules from './upload/SetRules.vue'
import ResultSuccess from './upload/ResultSuccess.vue'
import LarkDocumentSelector from './import/LarkDocumentSelector.vue'

const router = useRouter()
const route = useRoute()

const {
  params: { folderId },
  query: { id, folder_token }, // id为knowledgeID
} = route

const LarkDocumentSelectorRef = ref()
const SetRulesRef = ref()

const loading = ref(false)
const disabled = ref(false)
const active = ref(0)
const successInfo = ref<any>(null)

// 模拟数据
const selectedDocuments = ref([])

async function next() {
  disabled.value = true
  if (await LarkDocumentSelectorRef.value.validate()) {
    active.value = 1
  }
  disabled.value = false
}

async function prev() {
  active.value = 0
}

async function submit() {
  loading.value = true
  try {
    // 这里应该调用API导入飞书文档
    // const response = await DocumentApi.importLarkDocument({
    //   knowledge_id: id,
    //   folder_id: folderId,
    //   folder_token: folder_token,
    //   documents: selectedDocuments.value,
    //   rules: SetRulesRef.value.getRules()
    // })
    
    // 模拟API调用
    setTimeout(() => {
      successInfo.value = {
        message: '飞书文档导入成功',
        documents: selectedDocuments.value
      }
      active.value = 2
      loading.value = false
    }, 2000)
  } catch (error) {
    console.error('导入飞书文档失败:', error)
    ElMessage.error('导入飞书文档失败')
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.import-lark-document {
  .main-calc-height {
    min-height: calc(100vh - 200px);
  }
  
  .import-document__main {
    .import-document__component {
      flex: 1;
    }
  }
  
  .import-document__footer {
    padding: 16px 24px;
    background: #fff;
  }
}
</style>
