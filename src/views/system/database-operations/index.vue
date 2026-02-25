<template>
  <div class="gemini-container">
    <div class="page-header">
      <h2 class="page-title">数据库操作</h2>
      <p class="page-subtitle">
        系统核心数据管理中心 · 测试 · 重建 · 维护
      </p>
      <transition name="el-fade-in">
        <div v-if="debugInfo" class="debug-card">
          <span class="debug-label">Console:</span> {{ debugInfo }}
        </div>
      </transition>
    </div>

    <div class="content-grid">
      <div class="grid-column">
        <el-card class="gemini-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="header-icon">🛠️</span>
              <span class="header-title">功能测试</span>
            </div>
          </template>
          <div class="action-grid">
            <el-button plain @click="testClick">点击测试</el-button>
            <el-button plain @click="testRouter">路由跳转</el-button>
            <el-button plain @click="testConsole">控制台输出</el-button>
          </div>
        </el-card>

        <el-card class="gemini-card mt-24" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="header-icon">🗄️</span>
              <span class="header-title">SQL 数据库管理</span>
            </div>
          </template>
          
          <div class="section-block">
            <h4 class="sub-title warning-text">⚠️ 危险操作区</h4>
             <p class="section-desc">全量重建将清空所有数据，仅保留 admin 账号。</p>
            <el-button
              type="danger"
              class="w-100"
              @click="rebuildFullDatabaseConfirm"
              :loading="fullRebuildLoading"
              plain
            >
              <el-icon class="mr-2"><Delete /></el-icon>
              全部重建数据库 (慎用)
            </el-button>
          </div>

          <el-divider border-style="dashed" />

          <div class="section-block">
             <h4 class="sub-title">模块化维护</h4>
             <div class="action-grid col-2">
                <el-button type="warning" plain @click="rebuildKnowledgeDatabase(false)" :loading="rebuildLoading">
                  <el-icon class="mr-2"><Refresh /></el-icon> 重建知识库
                </el-button>
                <el-button type="danger" plain @click="rebuildKnowledgeDatabase(true)" :loading="rebuildLoading">
                   <el-icon class="mr-2"><Delete /></el-icon> 强制重建知识库
                </el-button>
                <el-button type="warning" plain @click="rebuildUserDatabase(false)" :loading="userRebuildLoading">
                   <el-icon class="mr-2"><Refresh /></el-icon> 重建用户库
                </el-button>
                <el-button type="danger" plain @click="rebuildUserDatabase(true)" :loading="userRebuildLoading">
                   <el-icon class="mr-2"><Key /></el-icon> 强制重建用户库
                </el-button>
             </div>
          </div>
          
          <el-divider border-style="dashed" />
          
          <div class="section-block">
            <h4 class="sub-title">健康检查</h4>
            <div class="action-grid col-2">
              <el-button type="info" bg @click="checkDatabaseStatus" :loading="checkLoading">
                <el-icon class="mr-2"><View /></el-icon> 检查状态
              </el-button>
              <el-button
                v-if="lastCheckMissingColumns.length > 0"
                type="success"
                bg
                @click="fixMissingColumns"
                :loading="fixMissingColumnsLoading"
              >
                <el-icon class="mr-2"><Refresh /></el-icon> 修复字段
              </el-button>
            </div>
          </div>
        </el-card>
      </div>

      <div class="grid-column">
        <el-card class="gemini-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="header-icon">🧬</span>
              <span class="header-title">Milvus 向量库</span>
            </div>
          </template>
          
          <div class="action-list">
             <el-button type="primary" bg class="w-100 mb-12" @click="getMilvusCollections" :loading="milvusLoading">
               <el-icon class="mr-2"><View /></el-icon> 查看集合列表
             </el-button>
             <el-button type="warning" bg class="w-100 mb-12" @click="clearMilvusCollection('')" :loading="milvusLoading">
               <el-icon class="mr-2"><Delete /></el-icon> 清空所有集合
             </el-button>
             <el-button type="danger" bg class="w-100" @click="showClearMilvusDialog" :loading="milvusLoading">
               <el-icon class="mr-2"><Delete /></el-icon> 清空指定集合
             </el-button>
          </div>

          <div v-if="milvusCollections.length > 0" class="collections-area mt-24">
            <h5 class="collections-title">当前集合 ({{ milvusCollections.length }})</h5>
            <div class="tags-wrapper">
              <el-tag
                v-for="collection in milvusCollections"
                :key="collection"
                class="gemini-tag"
                closable
                type="info"
                effect="light"
                @close="clearMilvusCollection(collection)"
              >
                {{ collection }}
              </el-tag>
            </div>
          </div>
        </el-card>

        <transition name="el-zoom-in-top">
          <div v-if="databaseMessage" class="message-card mt-24" :class="databaseMessageType">
            <div class="message-icon">
              <el-icon v-if="databaseMessageType === 'success'"><Check /></el-icon>
              <el-icon v-else-if="databaseMessageType === 'error'"><Close /></el-icon>
              <el-icon v-else><InfoFilled /></el-icon>
            </div>
            <div class="message-content">{{ databaseMessage }}</div>
          </div>
        </transition>
      </div>
    </div>

    <el-dialog
      v-model="clearMilvusDialogVisible"
      title="清除 Milvus 集合"
      width="480px"
      class="gemini-dialog"
      align-center
    >
      <div class="dialog-body">
        <p class="dialog-notice">
          <el-icon class="notice-icon"><Warning /></el-icon>
          此操作不可逆，请谨慎操作。
        </p>

        <el-form :model="clearMilvusForm" layout="vertical" class="mt-16">
          <el-form-item label="选择集合">
            <el-select
              v-model="clearMilvusForm.collection_name"
              placeholder="请选择要清除的集合"
              style="width: 100%"
              size="large"
            >
              <el-option
                v-for="collection in milvusCollections"
                :key="collection"
                :label="collection"
                :value="collection"
              />
            </el-select>
          </el-form-item>

          <el-form-item>
             <el-checkbox v-model="clearMilvusForm.confirm" label="我确认要清除选中的集合，数据将无法恢复" size="large"/>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <span class="dialog-footer">
          <el-button @click="clearMilvusDialogVisible = false" size="large">取消</el-button>
          <el-button
            type="danger"
            @click="confirmClearMilvusCollection"
            :disabled="!clearMilvusForm.confirm || !clearMilvusForm.collection_name"
            :loading="milvusLoading"
            size="large"
          >
            确认清除
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
// ... (Script 逻辑保持完全不变，此处省略以节省篇幅，请直接复用原代码中的 script setup 部分) ...
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Refresh,
  Delete,
  View,
  Key,
  Check,
  Close,
  InfoFilled,
  Warning
} from '@element-plus/icons-vue'
import knowledgeApi from '@/api/knowledge/knowledge'
import { rebuildUserDatabase as rebuildUserDatabaseApi, rebuildFullDatabase as rebuildFullDatabaseApi } from '@/api/user/user'
import { ElMessageBox } from 'element-plus'

const router = useRouter()

const debugInfo = ref('')

// 数据库管理相关状态
const rebuildLoading = ref(false)
const checkLoading = ref(false)
const fixMissingColumnsLoading = ref(false)
const userRebuildLoading = ref(false)
const fullRebuildLoading = ref(false)
const databaseMessage = ref('')
const databaseMessageType = ref('info')
const lastCheckMissingColumns = ref<string[]>([])

// Milvus管理相关状态
const milvusLoading = ref(false)
const milvusCollections = ref<string[]>([])
const clearMilvusDialogVisible = ref(false)
const clearMilvusForm = ref({
  collection_name: '',
  confirm: false
})

// 测试函数
const testClick = () => {
  console.log('测试点击事件成功')
  debugInfo.value = '测试点击事件成功'
}

const testRouter = () => {
  console.log('测试路由跳转')
  debugInfo.value = '测试路由跳转'
  router.push('/application')
}

const testConsole = () => {
  console.log('测试控制台输出')
  debugInfo.value = '测试控制台输出成功'
}

// 重建知识库数据库
const rebuildKnowledgeDatabase = async (forceRebuild: boolean) => {
  try {
    rebuildLoading.value = true
    databaseMessage.value = ''

    const action = forceRebuild ? '强制重建' : '重建'
    debugInfo.value = `正在${action}知识库数据库...`

    const result = await knowledgeApi.rebuildDatabase(forceRebuild, rebuildLoading)

    if (result.code === 200) {
      const message = `${action}成功: ${result.data.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'success'
      if (forceRebuild && result.data.tables) {
        databaseMessage.value += `\n重建的表: ${result.data.tables.join(', ')}`
      }
    } else {
      const message = `${action}失败: ${result.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'error'
    }
  } catch (error) {
    const action = forceRebuild ? '强制重建' : '重建'
    const message = `${action}异常: ${error}`
    debugInfo.value = message
    databaseMessage.value = message
    databaseMessageType.value = 'error'
  } finally {
    rebuildLoading.value = false
  }
}

// 全部重建数据库（二次确认）
const rebuildFullDatabaseConfirm = async () => {
  try {
    await ElMessageBox.confirm(
      '将清空应用、知识库、工具、模型、用户等所有数据，仅保留默认管理员 admin。此操作不可恢复，是否继续？',
      '确认全部重建',
      { confirmButtonText: '继续', cancelButtonText: '取消', type: 'warning' }
    )
    await ElMessageBox.confirm(
      '最后确认：所有数据将被清空，确定要执行吗？',
      '最后确认',
      { confirmButtonText: '确定执行', cancelButtonText: '取消', type: 'error' }
    )
    fullRebuildLoading.value = true
    databaseMessage.value = ''
    const result = await rebuildFullDatabaseApi(fullRebuildLoading)
    if (result.code === 200) {
      databaseMessage.value = result.data?.message || '全部重建完成'
      databaseMessageType.value = 'success'
      debugInfo.value = databaseMessage.value
    } else {
      databaseMessage.value = result.message || '全部重建失败'
      databaseMessageType.value = 'error'
      debugInfo.value = databaseMessage.value
    }
  } catch (e: any) {
    if (e !== 'cancel') {
      const msg = e?.response?.data?.detail || e?.message || '全部重建异常'
      databaseMessage.value = msg
      databaseMessageType.value = 'error'
      debugInfo.value = msg
    }
  } finally {
    fullRebuildLoading.value = false
  }
}

// 重建用户数据库
const rebuildUserDatabase = async (forceRebuild: boolean) => {
  try {
    userRebuildLoading.value = true
    databaseMessage.value = ''
    const action = forceRebuild ? '强制重建用户数据库' : '重建用户数据库'
    debugInfo.value = `正在${action}...`
    const result = await rebuildUserDatabaseApi(forceRebuild, userRebuildLoading)
    if (result.code === 200) {
      const message = result.data?.message || `${action}完成`
      databaseMessage.value = message
      databaseMessageType.value = 'success'
      debugInfo.value = message
    } else {
      databaseMessage.value = result.message || `${action}失败`
      databaseMessageType.value = 'error'
      debugInfo.value = databaseMessage.value
    }
  } catch (error: any) {
    const msg = error?.response?.data?.detail || error?.message || '重建用户数据库异常'
    databaseMessage.value = msg
    databaseMessageType.value = 'error'
    debugInfo.value = msg
  } finally {
    userRebuildLoading.value = false
  }
}

// 检查数据库状态
const checkDatabaseStatus = async () => {
  try {
    checkLoading.value = true
    databaseMessage.value = ''
    debugInfo.value = '正在检查数据库状态...'

    const result = await knowledgeApi.checkDatabaseStatus(checkLoading)

    if (result.code === 200) {
      const data = result.data
      lastCheckMissingColumns.value = data.missing_columns || []
      let message = `数据库状态: ${data.overall_status}`
      if (data.tables) {
        message += '\n\n表状态:'
        Object.entries(data.tables).forEach(([table, info]: [string, any]) => {
          message += `\n${table}: ${info.status}`
        })
      }
      if (data.missing_columns && data.missing_columns.length > 0) {
        message += `\n\n缺失字段: ${data.missing_columns.join(', ')}`
      }
      if (data.recommendations && data.recommendations.length > 0) {
        message += `\n\n建议: ${data.recommendations.join('; ')}`
      }
      debugInfo.value = message
      databaseMessage.value = message
      if (data.overall_status === 'healthy') {
        databaseMessageType.value = 'success'
      } else if (data.overall_status === 'warning') {
        databaseMessageType.value = 'warning'
      } else if (data.overall_status === 'critical') {
        databaseMessageType.value = 'error'
      } else {
        databaseMessageType.value = 'info'
      }
    } else {
      const message = `检查失败: ${result.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'error'
    }
  } catch (error) {
    const message = `检查异常: ${error}`
    debugInfo.value = message
    databaseMessage.value = message
    databaseMessageType.value = 'error'
  } finally {
    checkLoading.value = false
  }
}

// 修复缺失字段（如 document.is_active），不重建表、不丢数据
const fixMissingColumns = async () => {
  try {
    fixMissingColumnsLoading.value = true
    databaseMessage.value = ''
    debugInfo.value = '正在修复缺失字段...'
    const result = await knowledgeApi.fixMissingColumns(fixMissingColumnsLoading)
    if (result.code === 200) {
      databaseMessage.value = result.data?.message || '修复完成'
      databaseMessageType.value = 'success'
      debugInfo.value = databaseMessage.value
      lastCheckMissingColumns.value = []
      await checkDatabaseStatus()
    } else {
      databaseMessage.value = result.message || '修复失败'
      databaseMessageType.value = 'error'
      debugInfo.value = databaseMessage.value
    }
  } catch (error: any) {
    const msg = error?.response?.data?.detail || error?.message || '修复异常'
    databaseMessage.value = msg
    databaseMessageType.value = 'error'
    debugInfo.value = msg
  } finally {
    fixMissingColumnsLoading.value = false
  }
}

// Milvus集合管理方法
const getMilvusCollections = async () => {
  try {
    milvusLoading.value = true
    databaseMessage.value = ''
    debugInfo.value = '正在获取Milvus集合列表...'

    const result = await knowledgeApi.getMilvusCollections(milvusLoading)

    if (result.code === 200) {
      milvusCollections.value = result.data.collections || []
      const message = `获取Milvus集合成功，共 ${milvusCollections.value.length} 个集合`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'success'
    } else {
      const message = `获取Milvus集合失败: ${result.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'error'
    }
  } catch (error) {
    const message = `获取Milvus集合异常: ${error}`
    debugInfo.value = message
    databaseMessage.value = message
    databaseMessageType.value = 'error'
  } finally {
    milvusLoading.value = false
  }
}

const clearMilvusCollection = async (collectionName: string) => {
  try {
    milvusLoading.value = true
    databaseMessage.value = ''
    const action = collectionName ? `清除集合 ${collectionName}` : '清除所有集合'
    debugInfo.value = `正在${action}...`

    const result = await knowledgeApi.clearMilvusCollections(collectionName, milvusLoading)

    if (result.code === 200) {
      const message = `${action}成功: ${result.data.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'success'
      await getMilvusCollections()
    } else {
      const message = `${action}失败: ${result.message}`
      debugInfo.value = message
      databaseMessage.value = message
      databaseMessageType.value = 'error'
    }
  } catch (error) {
    const action = collectionName ? `清除集合 ${collectionName}` : '清除所有集合'
    const message = `${action}异常: ${error}`
    debugInfo.value = message
    databaseMessage.value = message
    databaseMessageType.value = 'error'
  } finally {
    milvusLoading.value = false
  }
}

const showClearMilvusDialog = () => {
  clearMilvusForm.value = {
    collection_name: '',
    confirm: false
  }
  clearMilvusDialogVisible.value = true
}

const confirmClearMilvusCollection = async () => {
  if (!clearMilvusForm.value.collection_name || !clearMilvusForm.value.confirm) {
    return
  }
  await clearMilvusCollection(clearMilvusForm.value.collection_name)
  clearMilvusDialogVisible.value = false
}
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 24px;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  color: #3c4043;
}

.page-header {
  text-align: center;
  margin-bottom: 40px;

  .page-title {
    font-size: 36px;
    font-weight: 700;
    margin: 0 0 12px;
    background: linear-gradient(90deg, #1d1d1f 0%, #4285f4 40%, #d96570 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.5px;
  }

  .page-subtitle {
    font-size: 16px;
    color: #5f6368;
    margin: 0 auto;
    max-width: 600px;
  }

  .debug-card {
    display: inline-block;
    margin-top: 16px;
    padding: 8px 16px;
    background: #f8f9fa;
    border: 1px solid #e8eaed;
    border-radius: 8px;
    font-family: 'Roboto Mono', monospace;
    font-size: 12px;
    color: #5f6368;
    
    .debug-label {
      color: #ea4335;
      font-weight: 600;
    }
  }
}

.content-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 24px;
  
  @media (max-width: 900px) {
    grid-template-columns: 1fr;
  }
}

.gemini-card {
  border: none;
  border-radius: 16px;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.04);
  background: #ffffff;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
  overflow: visible;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 30px rgba(0, 0, 0, 0.08);
  }

  :deep(.el-card__header) {
    border-bottom: 1px solid #f1f3f4;
    padding: 16px 24px;
  }
  
  :deep(.el-card__body) {
    padding: 24px;
  }
}

.card-header {
  display: flex;
  align-items: center;
  gap: 12px;

  .header-icon {
    font-size: 20px;
  }

  .header-title {
    font-size: 18px;
    font-weight: 600;
    color: #202124;
  }
}

.section-block {
  margin-bottom: 24px;
  
  &:last-child {
    margin-bottom: 0;
  }

  .sub-title {
    font-size: 14px;
    font-weight: 600;
    color: #5f6368;
    margin: 0 0 12px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    
    &.warning-text {
      color: #ea4335;
    }
  }
  
  .section-desc {
    font-size: 13px;
    color: #80868b;
    margin-bottom: 16px;
    line-height: 1.5;
  }
}

.action-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
  
  &.col-2 {
    grid-template-columns: 1fr 1fr;
  }
}

.action-list {
  display: flex;
  flex-direction: column;
}

.tags-wrapper {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  
  .gemini-tag {
    border-radius: 12px;
    padding: 0 12px;
    height: 32px;
    line-height: 30px;
  }
}

.message-card {
  padding: 16px;
  border-radius: 12px;
  display: flex;
  gap: 12px;
  align-items: flex-start;
  font-size: 14px;
  line-height: 1.5;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);

  .message-icon {
    font-size: 18px;
    margin-top: 2px;
  }

  &.success {
    background: #e6f4ea;
    color: #137333;
  }
  
  &.error {
    background: #fce8e6;
    color: #c5221f;
  }
  
  &.info, &.warning {
    background: #e8f0fe;
    color: #1967d2;
  }
}

.dialog-notice {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px;
  background: #fef7e0;
  color: #b06000;
  border-radius: 8px;
  font-size: 14px;
  
  .notice-icon {
    font-size: 18px;
  }
}

.mr-2 { margin-right: 7px; }
.mb-12 { margin-bottom: 12px; }
.mt-24 { margin-top: 24px; }
.mt-16 { margin-top: 16px; }
.w-100 { width: 100%; }

/* Gemini Style Utility overrides */
:deep(.el-button) {
  border-radius: 8px;
  font-weight: 500;
  height: 36px;
}

:deep(.el-button--primary) {
  background: #1a73e8;
  border-color: #1a73e8;
  
  &:hover {
    background: #1557b0;
    border-color: #1557b0;
  }
}
</style>