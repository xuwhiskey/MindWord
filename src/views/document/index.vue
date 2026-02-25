<template>
  <div class="document-page">
    <div class="page-header">
      <h2 class="title">{{ $t('common.fileUpload.document') }}</h2>
    </div>

    <el-card shadow="never" class="main-card">
      <div class="toolbar-wrapper">
        <div class="toolbar-left">
          <template v-if="!isShared">
            <el-button-group class="mr-12">
              <el-button
                v-if="knowledgeDetail?.type === 0 && permissionPrecise.doc_create(id)"
                type="primary"
                icon="Upload"
                @click="router.push({ path: `/knowledge/document/upload/${folderId}`, query: { id: id } })"
              >
                {{ $t('views.document.uploadDocument') }}
              </el-button>
              
              <el-button
                v-if="knowledgeDetail?.type === 1 && permissionPrecise.doc_create(id)"
                type="primary"
                icon="Link"
                @click="importDoc"
              >
                {{ $t('views.document.importDocument') }}
              </el-button>

              <el-button
                v-if="knowledgeDetail?.type === 2 && permissionPrecise.doc_create(id)"
                type="primary"
                icon="Link"
                @click="router.push({ path: `/knowledge/import/${folderId}`, query: { id: id, folder_token: knowledgeDetail?.meta.folder_token } })"
              >
                {{ $t('views.document.importDocument') }}
              </el-button>
            </el-button-group>

            <div class="secondary-actions">
              <el-tooltip v-if="permissionPrecise.doc_vector(id)" :content="$t('views.knowledge.setting.vectorization')" placement="top">
                <el-button
                  circle
                  plain
                  icon="Cpu"
                  @click="batchRefresh"
                  :disabled="multipleSelection.length === 0"
                />
              </el-tooltip>

              <el-tooltip v-if="permissionPrecise.doc_migrate(id)" :content="$t('views.document.setting.migration')" placement="top">
                <el-button
                  circle
                  plain
                  icon="Switch"
                  @click="openknowledgeDialog()"
                  :disabled="multipleSelection.length === 0"
                />
              </el-tooltip>

              <el-tooltip v-if="knowledgeDetail?.type === 1 && permissionPrecise.doc_sync(id)" :content="$t('views.document.syncDocument')" placement="top">
                <el-button
                  circle
                  plain
                  icon="Refresh"
                  :disabled="multipleSelection.length === 0"
                  @click="syncMulDocument"
                />
              </el-tooltip>

              <el-tooltip content="重置卡住文档" placement="top" v-if="hasStuckDocuments">
                <el-button circle plain type="warning" icon="Warning" @click="manualResetStuckDocuments" />
              </el-tooltip>
            </div>
          </template>
        </div>

        <div class="toolbar-right">
          <transition name="el-fade-in">
            <div class="sse-capsule mr-12" v-if="isSSEConnected || hasProcessingDocuments">
              <div class="status-dot" :class="{ 'active': isSSEConnected }"></div>
              <span class="status-text">
                {{ isSSEConnected ? '实时同步中' : '连接中...' }}
              </span>
              <el-divider direction="vertical" />
              <el-button 
                type="primary" 
                link 
                size="small" 
                @click="isSSEConnected ? manualStopSSE() : manualRestartSSE()"
              >
                {{ isSSEConnected ? '暂停' : '重连' }}
              </el-button>
            </div>
          </transition>

          <el-input
            v-model="filterText"
            :placeholder="$t('common.searchBar.placeholder')"
            prefix-icon="Search"
            class="search-input"
            @change="getList"
            clearable
          />
        </div>
      </div>

      <transition name="el-zoom-in-top">
        <div v-if="batchDeleteLoading" class="progress-bar-wrapper">
          <span class="label">正在删除... {{ deleteProgress }}%</span>
          <el-progress 
            :percentage="deleteProgress" 
            :stroke-width="4" 
            :show-text="false"
            status="exception"
            class="progress-bar"
          />
        </div>
      </transition>

      <div class="table-container">
        <app-table
          ref="multipleTableRef"
          :data="documentData"
          :pagination-config="paginationConfig"
          :quick-create="knowledgeDetail?.type === 0 && permissionPrecise.doc_create(id) && !isShared"
          @sizeChange="handleSizeChange"
          @changePage="getList"
          @cell-mouse-enter="cellMouseEnter"
          @cell-mouse-leave="cellMouseLeave"
          @creatQuick="creatQuickHandle"
          @row-click="rowClickHandle"
          @selection-change="handleSelectionChange"
          @sort-change="handleSortChange"
          v-loading="loading"
          :row-key="(row: any) => row.id"
          :storeKey="storeKey"
        >
          <el-table-column type="selection" width="50" :reserve-selection="true" v-if="!isShared" />
          
          <el-table-column prop="name" :label="$t('views.document.table.name')" min-width="280">
            <template #default="{ row }">
              <div class="name-cell">
                <el-icon class="file-icon"><Document /></el-icon>
                <ReadWrite
                  v-if="!isShared"
                  @change="editName($event, row.id)"
                  :data="row.name"
                  :showEditIcon="row.id === currentMouseId"
                  class="name-text"
                />
                <span v-else class="name-text">{{ row.name }}</span>
              </div>
            </template>
          </el-table-column>
          
          <el-table-column prop="status" :label="$t('views.document.fileStatus.label')" width="140">
            <template #header>
              <div class="filter-header">
                <span>{{ $t('views.document.fileStatus.label') }}</span>
                <el-dropdown trigger="click" @command="dropdownHandle">
                  <span class="filter-icon" :class="{ active: filterMethod['status'] }">
                    <el-icon><Filter /></el-icon>
                  </span>
                  <template #dropdown>
                    <el-dropdown-menu class="filter-dropdown">
                      <el-dropdown-item :command="beforeCommand('status', '')">{{ $t('views.document.table.all') }}</el-dropdown-item>
                      <el-dropdown-item :command="beforeCommand('status', State.SUCCESS)">{{ $t('views.document.fileStatus.SUCCESS') }}</el-dropdown-item>
                      <el-dropdown-item :command="beforeCommand('status', State.FAILURE)">{{ $t('views.document.fileStatus.FAILURE') }}</el-dropdown-item>
                      <el-dropdown-item :command="beforeCommand('status', State.PENDING)">{{ $t('views.document.fileStatus.PENDING') }}</el-dropdown-item>
                      </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </template>
            <template #default="{ row }">
              <StatusValue :status="row.status" :status-meta="row.status_meta"></StatusValue>
            </template>
          </el-table-column>

          <el-table-column prop="char_length" :label="$t('views.document.table.char_length')" align="right" min-width="100" sortable>
            <template #default="{ row }">
              <span class="mono-number">{{ numberFormat(row.char_length) }}</span>
            </template>
          </el-table-column>

          <el-table-column prop="paragraph_count" :label="$t('views.document.table.paragraph')" align="right" min-width="90" sortable>
             <template #default="{ row }">
              <span class="mono-number">{{ row.paragraph_count }}</span>
            </template>
          </el-table-column>

          <el-table-column width="120" :label="$t('views.document.enableStatus.label')">
             <template #default="{ row }">
                <div class="status-badge" :class="row.is_active ? 'enabled' : 'disabled'">
                  {{ row.is_active ? $t('common.status.enabled') : $t('common.status.disabled') }}
                </div>
             </template>
          </el-table-column>

          <el-table-column prop="update_time" :label="$t('views.document.table.updateTime')" width="170" sortable>
            <template #default="{ row }">
              <span class="time-text">{{ datetimeFormat(row.update_time) }}</span>
            </template>
          </el-table-column>

          <el-table-column :label="$t('common.operation')" width="140" fixed="right" v-if="!isShared">
            <template #default="{ row }">
              <div class="operation-cell" @click.stop>
                <el-switch
                  size="small"
                  v-model="row.is_active"
                  :before-change="() => changeState(row)"
                  v-if="permissionPrecise.doc_edit(id)"
                  class="mr-8"
                />
                
                <el-dropdown trigger="click">
                  <el-button link type="primary" class="more-btn">
                    <el-icon><MoreFilled /></el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu class="modern-dropdown">
                      <el-dropdown-item v-if="permissionPrecise.doc_vector(id)" @click.stop="refreshDocument(row)">
                        <el-icon><Refresh /></el-icon> {{ $t('views.knowledge.setting.vectorization') }}
                      </el-dropdown-item>
                      <el-dropdown-item v-if="permissionPrecise.doc_export(id)" @click.stop="exportDocument(row)">
                        <el-icon><Download /></el-icon> {{ $t('views.document.setting.export') }}
                      </el-dropdown-item>
                      <el-dropdown-item divided v-if="permissionPrecise.doc_delete(id)" @click.stop="deleteDocument(row)" class="danger-item">
                        <el-icon><Delete /></el-icon> {{ $t('common.delete') }}
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </template>
          </el-table-column>
        </app-table>
      </div>
    </el-card>

    <transition name="slide-up">
      <div class="floating-toolbar" v-if="multipleSelection.length !== 0">
        <div class="toolbar-content">
          <div class="left-section">
            <span class="selection-count">{{ multipleSelection.length }}</span>
            <span class="selection-text">{{ $t('common.selected') }} {{ $t('views.document.items') }}</span>
            <el-button link type="primary" @click="clearSelection">{{ $t('common.clear') }}</el-button>
          </div>
          
          <div class="right-section">
            <el-button round v-if="permissionPrecise.doc_vector(id)" @click="cancelTaskHandle(1)">
              {{ $t('views.document.setting.cancelVectorization') }}
            </el-button>
            <el-button type="danger" round icon="Delete" v-if="permissionPrecise.doc_delete(id)" :loading="batchDeleteLoading" @click="batchDeleteDocuments">
              {{ $t('common.delete') }}
            </el-button>
          </div>
        </div>
      </div>
    </transition>

    <EmbeddingContentDialog ref="embeddingContentDialogRef"></EmbeddingContentDialog>
    <ImportDocumentDialog ref="ImportDocumentDialogRef" :title="title" @refresh="refresh" />
    <SyncWebDialog ref="SyncWebDialogRef" @refresh="refresh" />
    <SelectKnowledgeDialog ref="selectKnowledgeDialogRef" @refresh="refreshMigrate" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, onActivated, computed } from 'vue'
import { useRouter, useRoute, onBeforeRouteLeave, onBeforeRouteUpdate } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Link, Cpu, Switch, Refresh, Delete, Search, Document, Filter, MoreFilled, Download, Warning } from '@element-plus/icons-vue'
import ImportDocumentDialog from './component/ImportDocumentDialog.vue'
import SyncWebDialog from '@/views/knowledge/component/SyncWebDialog.vue'
import SelectKnowledgeDialog from './component/SelectKnowledgeDialog.vue'
import { numberFormat } from '@/utils/common'
import { datetimeFormat } from '@/utils/time'
import { MsgSuccess, MsgConfirm, MsgError } from '@/utils/message'
import useStore from '@/stores'
import StatusValue from '@/views/document/component/Status.vue'
import EmbeddingContentDialog from '@/views/document/component/EmbeddingContentDialog.vue'
import { TaskType, State } from '@/utils/status'
import { t } from '@/locales'
import permissionMap from '@/permission'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'
import { backgroundTaskManager } from '@/utils/background-task-manager'

const route = useRoute()
const router = useRouter()
const { params: { id: routeId, knowledgeId, folderId } } = route as any
const id = routeId || knowledgeId
const { common } = useStore()
const storeKey = 'documents'

// --- 路由守卫 ---
onBeforeRouteUpdate(() => {
  common.savePage(storeKey, null)
  common.saveCondition(storeKey, null)
})
onBeforeRouteLeave((to: any) => {
  if (to.name !== 'Paragraph') {
    common.savePage(storeKey, null)
    common.saveCondition(storeKey, null)
  } else {
    common.saveCondition(storeKey, {
      filterText: filterText.value,
      filterMethod: filterMethod.value,
    })
  }
})

// --- 计算属性 ---
const isShared = computed(() => folderId === 'share')
const apiType = computed(() => {
  if (route.path.includes('shared')) return 'systemShare'
  else if (route.path.includes('resource-management')) return 'systemManage'
  else if (route.path.includes('share/')) return 'workspaceShare'
  else return 'workspace'
})
const permissionPrecise = computed(() => permissionMap['knowledge'][apiType.value])
const beforePagination = computed(() => common.paginationConfig[storeKey])
const beforeSearch = computed(() => common.search[storeKey])

// --- 状态变量 ---
const embeddingContentDialogRef = ref()
const SyncWebDialogRef = ref()
const ImportDocumentDialogRef = ref()
const selectKnowledgeDialogRef = ref()
const multipleTableRef = ref()

const loading = ref(false)
const filterText = ref('')
const filterMethod = ref<any>({})
const orderBy = ref<string>('')
const documentData = ref<any[]>([])
const currentMouseId = ref(null)
const knowledgeDetail = ref<any>({})
const paginationConfig = ref({ current_page: 1, page_size: 10, total: 0 })
const multipleSelection = ref<any[]>([])
const title = ref('')
const batchDeleteLoading = ref(false)
const deleteProgress = ref(0)

// SSE 状态简化
const isSSEConnected = ref(false)
const processingDocuments = ref<Set<string>>(new Set())

// --- 核心逻辑方法 ---

const getList = (bool?: boolean) => {
  const param = {
    ...(filterText.value && { name: filterText.value }),
    ...filterMethod.value,
    order_by: orderBy.value,
    folder_id: folderId,
  }
  loadSharedApi({ type: 'document', isShared: isShared.value, systemType: apiType.value })
    .getDocumentPage(id as string, paginationConfig.value, param, bool ? undefined : loading)
    .then((res: any) => {
      documentData.value = res.data.records
      paginationConfig.value.total = res.data.total
      checkProcessingDocuments()
    })
}

const getDetail = () => {
  loadSharedApi({ type: 'knowledge', isShared: isShared.value, systemType: apiType.value })
    .getKnowledgeDetail(id, loading)
    .then((res: any) => { knowledgeDetail.value = res.data })
}

// 检查是否有处理中的文档，控制SSE和UI状态
const checkProcessingDocuments = () => {
  const processingDocs = documentData.value.filter((doc: any) => {
    if (!doc.name || doc.name === '未知文档') return false
    return ['processing', 'pending', 'vectorizing', 'generating_questions', 'chunking', 'queued'].includes(doc.status)
  })
  
  if (processingDocs.length > 0) {
    processingDocs.forEach((doc: any) => processingDocuments.value.add(doc.id))
    if (!isSSEConnected.value) {
      startSSE() // 委托给 BackgroundTaskManager
    }
  }
}

const hasProcessingDocuments = computed(() => {
  return documentData.value.some((doc: any) => 
    ['processing', 'pending', 'vectorizing', 'generating_questions', 'queued', 'chunking'].includes(doc.status)
  )
})

const hasStuckDocuments = computed(() => {
  const PROCESSING_TIMEOUT = 30 * 60 * 1000 
  const currentTime = Date.now()
  return documentData.value.some((doc: any) => {
    const isStuck = ['processing', 'pending', 'vectorizing', 'generating_questions', 'chunking', 'queued'].includes(doc.status)
    const processingDuration = currentTime - new Date(doc.update_time).getTime()
    return isStuck && processingDuration > PROCESSING_TIMEOUT
  })
})

// --- SSE & BackgroundTask 集成 ---

// 启动 SSE (委托)
const startSSE = async () => {
  try {
    isSSEConnected.value = true
    await backgroundTaskManager.initSSEConnection()
  } catch (error) {
    console.error('SSE start failed:', error)
    isSSEConnected.value = false
  }
}

// 手动停止
const manualStopSSE = () => {
  // 这里的停止只是前端不再响应，或者调用 backgroundTaskManager 的停止方法(如果有暴露)
  // 这里简化为重置本地状态
  isSSEConnected.value = false
  processingDocuments.value.clear()
  // backgroundTaskManager.stopSSE() // 如果有这个api
}

// 手动重启
const manualRestartSSE = () => {
  manualStopSSE()
  setTimeout(() => {
    if (hasProcessingDocuments.value) startSSE()
    else MsgSuccess('当前无处理中文档')
  }, 500)
}

// 接收 BackgroundTask 的更新
const handleBackgroundTaskUpdate = (eventType: string, data: any) => {
  // 只处理核心状态更新，移除冗余的 log 和 switch
  if (['document_status_update', 'document_chunking', 'document_vectorizing', 'document_generating_questions', 'document_pending', 'document_processing'].includes(eventType)) {
    handleDocumentStatusUpdate(data)
  } else if (eventType === 'document_completed') {
    handleDocumentCompleted(data)
  } else if (eventType === 'document_failed') {
    handleDocumentFailed(data)
  }
}

// 更新本地数据
const handleDocumentStatusUpdate = (data: any) => {
  if (!data) return
  const { document_id, documentId, status, status_meta, statusMeta, message } = data
  const docId = documentId || document_id
  const meta = statusMeta || status_meta || { status_message: message }
  
  if (!docId || !status) return
  
  const docIndex = documentData.value.findIndex((doc: any) => doc.id === docId)
  if (docIndex !== -1) {
    documentData.value[docIndex].status = status
    documentData.value[docIndex].status_meta = meta
    documentData.value[docIndex].update_time = new Date().toISOString()
  }
}

const handleDocumentCompleted = (data: any) => {
  handleDocumentStatusUpdate({ ...data, status: 'completed' })
  // 完成后从处理队列移除
  const docId = data.documentId || data.document_id
  processingDocuments.value.delete(docId)
  if (processingDocuments.value.size === 0) {
    // 全部完成，可选刷新一次列表以确保数据同步
    getList()
  }
}

const handleDocumentFailed = (data: any) => {
  handleDocumentStatusUpdate({ ...data, status: 'failed' })
  const docId = data.documentId || data.document_id
  processingDocuments.value.delete(docId)
}

// --- 业务操作 ---

const importDoc = () => {
  title.value = t('views.document.importDocument')
  ImportDocumentDialogRef.value.open()
}

const batchRefresh = () => {
  const arr: string[] = multipleSelection.value.map((v) => v.id)
  embeddingContentDialogRef.value?.open((stateList: Array<string>) => {
    loadSharedApi({ type: 'document', systemType: apiType.value })
      .putBatchRefresh(id, arr, stateList, loading)
      .then(() => {
        MsgSuccess(t('views.document.tip.vectorizationSuccess'))
        multipleTableRef.value?.clearSelection()
        getList()
      })
  })
}

const batchDeleteDocuments = () => {
  if (multipleSelection.value.length === 0) return MsgError(t('views.document.tip.noSelection'))
  
  const totalParagraphs = multipleSelection.value.reduce((sum, doc) => sum + (doc.paragraph_count || 0), 0)
  
  MsgConfirm(
    `${t('views.document.delete.confirmTitle1')} ${multipleSelection.value.length} ${t('views.document.delete.confirmTitle2')}`,
    `${t('views.document.delete.confirmMessage1')} ${totalParagraphs} ${t('views.document.delete.confirmMessage2')}`,
    { confirmButtonText: t('common.confirm'), confirmButtonClass: 'danger' }
  ).then(async () => {
    try {
      batchDeleteLoading.value = true
      deleteProgress.value = 0
      const totalDocs = multipleSelection.value.length
      
      for (let i = 0; i < totalDocs; i++) {
        const doc = multipleSelection.value[i]
        try {
          await loadSharedApi({ type: 'document', systemType: apiType.value }).delDocument(id, doc.id, loading)
          deleteProgress.value = Math.round(((i + 1) / totalDocs) * 100)
        } catch (e) { console.error(e) }
      }
      MsgSuccess(t('common.deleteSuccess'))
      multipleTableRef.value?.clearSelection()
      getList()
    } finally {
      batchDeleteLoading.value = false
      deleteProgress.value = 0
    }
  })
}

const manualResetStuckDocuments = () => {
  const stuckDocs = documentData.value.filter((doc: any) => {
    const isStuck = ['processing', 'pending', 'vectorizing', 'generating_questions', 'chunking', 'queued'].includes(doc.status)
    const processingDuration = Date.now() - new Date(doc.update_time).getTime()
    return isStuck && processingDuration > 30 * 60 * 1000
  })

  if (stuckDocs.length > 0) {
    MsgConfirm(
      `检测到 ${stuckDocs.length} 个卡住文档`,
      '确认重置？将标记为失败。',
      { confirmButtonClass: 'danger' }
    ).then(async () => {
      for (const doc of stuckDocs) {
        await loadSharedApi({ type: 'document', systemType: apiType.value })
          .putDocument(id, doc.id, { status: 'failed', status_meta: { status_message: '手动重置' } }, loading)
      }
      MsgSuccess('重置成功')
      getList()
    })
  }
}

// --- 辅助函数 ---
const handleSelectionChange = (val: any[]) => { multipleSelection.value = val }
const handleSizeChange = () => { paginationConfig.value.current_page = 1; getList() }
const handleSortChange = ({ prop, order }: any) => { orderBy.value = order === 'ascending' ? prop : `-${prop}`; getList() }
const dropdownHandle = (obj: any) => { filterMethod.value[obj.attr] = obj.command; if(obj.attr === 'status') filterMethod.value['task_type'] = obj.task_type; getList() }
const beforeCommand = (attr: string, val: any, task_type?: number) => ({ attr, command: val, task_type })
const cellMouseEnter = (row: any) => { currentMouseId.value = row.id }
const cellMouseLeave = () => { currentMouseId.value = null }
const clearSelection = () => { multipleTableRef.value?.clearSelection() }
const cancelTaskHandle = (val: any) => {
  const ids = multipleSelection.value.map(v => v.id)
  loadSharedApi({ type: 'document', systemType: apiType.value })
    .putBatchCancelTask(id, { id_list: ids, type: val }, loading)
    .then(() => { MsgSuccess(t('views.document.tip.cancelSuccess')); multipleTableRef.value?.clearSelection() })
}
const refreshDocument = (row: any) => {
  embeddingContentDialogRef.value?.open((stateList: Array<string>) => {
    loadSharedApi({ type: 'document', systemType: apiType.value }).putDocumentRefresh(row.knowledge_id, row.id, stateList)
      .then(() => getList())
  })
}
const deleteDocument = (row: any) => {
  MsgConfirm(`${t('views.document.delete.confirmTitle3')} ${row.name} ?`, `${t('views.document.delete.confirmMessage1')} ${row.paragraph_count}`, { confirmButtonClass: 'danger' })
    .then(() => loadSharedApi({ type: 'document', systemType: apiType.value }).delDocument(id, row.id, loading).then(() => { MsgSuccess(t('common.deleteSuccess')); getList() }))
}
const editName = (val: string, docId: string) => {
  if (val) loadSharedApi({ type: 'document', systemType: apiType.value }).putDocument(id, docId, { name: val }, loading).then(() => { MsgSuccess(t('common.modifySuccess')); getList() })
  else MsgError(t('views.document.tip.nameMessage'))
}
const changeState = (row: any) => {
  loadSharedApi({ type: 'document', systemType: apiType.value }).putDocument(id, row.id, { is_active: !row.is_active }, loading).then(() => { MsgSuccess(!row.is_active ? t('common.status.enableSuccess') : t('common.status.disableSuccess')); row.is_active = !row.is_active })
}
const rowClickHandle = (row: any, column: any) => { if (column?.type !== 'selection') router.push({ path: `/paragraph/${id}/${row.id}`, query: { type: apiType.value, isShared: isShared.value ? 'true' : 'false' } }) }
const creatQuickHandle = (val: string) => { loading.value = true; loadSharedApi({ type: 'document', systemType: apiType.value }).putMulDocument(id, [{ name: val }]).then(() => { getList(); MsgSuccess(t('common.createSuccess')) }).finally(() => loading.value = false) }
const syncMulDocument = () => { const ids = multipleSelection.value.map(v => v.id); loadSharedApi({ type: 'document', systemType: apiType.value }).putMulSyncDocument(id, ids, loading).then(() => { MsgSuccess(t('views.document.sync.successMessage')); getList() }) }
const syncDocument = (row: any) => {
  // ... 简化原有逻辑 ...
  loadSharedApi({ type: 'document', systemType: apiType.value }).putDocumentSync(row.knowledge_id, row.id).then(() => getList())
}
const exportDocument = (row: any) => { loadSharedApi({ type: 'document', systemType: apiType.value }).exportDocument(row.name, row.knowledge_id, row.id, loading).then(() => MsgSuccess(t('common.exportSuccess'))) }
const exportDocumentZip = (row: any) => { loadSharedApi({ type: 'document', systemType: apiType.value }).exportDocumentZip(row.name, row.knowledge_id, row.id, loading).then(() => MsgSuccess(t('common.exportSuccess'))) }
const downloadDocument = (row: any) => { loadSharedApi({ type: 'document', systemType: apiType.value }).getDownloadSourceFile(id, row.id, row.name) }
const openknowledgeDialog = (row?: any) => { selectKnowledgeDialogRef.value.open(row ? [row.id] : multipleSelection.value.map(v => v.id)) }
const refreshMigrate = () => { multipleTableRef.value?.clearSelection(); getList() }
const refresh = () => { paginationConfig.value.current_page = 1; getList() }

// --- 生命周期 ---
onMounted(() => {
  getDetail()
  if (beforePagination.value) paginationConfig.value = beforePagination.value
  if (beforeSearch.value) { filterText.value = beforeSearch.value.filterText; filterMethod.value = beforeSearch.value.filterMethod }
  getList()
  backgroundTaskManager.registerVueUpdateCallback(handleBackgroundTaskUpdate)
  setTimeout(checkProcessingDocuments, 1000)
})

onActivated(() => {
  getList()
  setTimeout(checkProcessingDocuments, 500)
})

onBeforeUnmount(() => {
  backgroundTaskManager.unregisterVueUpdateCallback()
})
</script>

<style lang="scss" scoped>
.document-page {
  height: 100%;
  padding: 16px 24px;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  background-color: var(--el-bg-color-page);

  .page-header {
    margin-bottom: 16px;
    .title {
      margin: 0;
      font-size: 18px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }

  .main-card {
    flex: 1;
    display: flex;
    flex-direction: column;
    border: none;
    border-radius: 8px;
    background-color: var(--el-bg-color);
    box-shadow: 0 1px 4px rgba(0,0,0,0.05);
    
    :deep(.el-card__body) {
      padding: 0;
      height: 100%;
      display: flex;
      flex-direction: column;
    }
  }

  .toolbar-wrapper {
    padding: 16px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--el-border-color-lighter);

    .toolbar-left {
      display: flex;
      align-items: center;
      
      .secondary-actions {
        display: flex;
        gap: 8px;
        padding-left: 16px;
        margin-left: 16px;
        border-left: 1px solid var(--el-border-color-lighter);
      }
    }

    .toolbar-right {
      display: flex;
      align-items: center;
      gap: 16px;

      .search-input {
        width: 240px;
        transition: width 0.3s;
        &:focus-within { width: 300px; }
      }

      .sse-capsule {
        display: flex;
        align-items: center;
        background-color: var(--el-fill-color-light);
        padding: 4px 12px;
        border-radius: 14px;
        font-size: 12px;
        border: 1px solid var(--el-border-color-lighter);

        .status-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background-color: var(--el-color-warning);
          margin-right: 6px;
          &.active {
            background-color: var(--el-color-success);
            box-shadow: 0 0 0 2px rgba(var(--el-color-success-rgb), 0.2);
          }
        }
        .status-text {
          color: var(--el-text-color-regular);
          margin-right: 8px;
        }
      }
    }
  }

  .progress-bar-wrapper {
    background-color: var(--el-color-danger-light-9);
    padding: 8px 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    .label { color: var(--el-color-danger); font-size: 12px; margin-right: 12px; }
    .progress-bar { width: 300px; }
  }

  .table-container {
    flex: 1;
    overflow: hidden;
    
    .name-cell {
      display: flex;
      align-items: center;
      .file-icon { font-size: 16px; color: var(--el-text-color-secondary); margin-right: 8px; }
      .name-text { font-weight: 500; color: var(--el-text-color-primary); }
    }

    .filter-header {
      display: flex; align-items: center; cursor: pointer;
      .filter-icon { 
        margin-left: 4px; color: var(--el-text-color-placeholder); 
        &.active { color: var(--el-color-primary); }
      }
    }

    .status-badge {
      display: inline-flex; align-items: center; font-size: 12px;
      &:before { content: ''; width: 6px; height: 6px; border-radius: 50%; margin-right: 6px; }
      &.enabled:before { background-color: var(--el-color-success); }
      &.disabled:before { background-color: var(--el-text-color-secondary); }
      &.disabled { color: var(--el-text-color-secondary); }
    }

    .operation-cell {
      display: flex; align-items: center; justify-content: flex-start;
      .more-btn { padding: 4px; height: auto; color: var(--el-text-color-secondary); &:hover { color: var(--el-color-primary); } }
    }
    
    .mono-number { font-family: var(--el-font-family-monospace); color: var(--el-text-color-regular); }
    .time-text { font-size: 12px; color: var(--el-text-color-secondary); }
  }
}

// 底部悬浮操作栏
.floating-toolbar {
  position: fixed;
  bottom: 32px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 100;
  
  .toolbar-content {
    background: rgba(255, 255, 255, 0.95);
    backdrop-filter: blur(12px);
    border: 1px solid var(--el-border-color-light);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
    border-radius: 32px;
    padding: 8px 16px 8px 24px;
    display: flex;
    align-items: center;
    gap: 48px;

    .left-section {
      display: flex; align-items: center; gap: 8px; font-size: 14px;
      .selection-count { background: var(--el-color-primary); color: #fff; padding: 0 8px; border-radius: 10px; font-weight: bold; font-size: 12px; line-height: 20px; }
      .selection-text { color: var(--el-text-color-regular); }
    }

    .right-section { display: flex; gap: 8px; }
  }
}

// 动画
.slide-up-enter-active, .slide-up-leave-active { transition: all 0.3s cubic-bezier(0.25, 0.8, 0.5, 1); }
.slide-up-enter-from, .slide-up-leave-to { opacity: 0; transform: translate(-50%, 20px); }

// Table 覆盖
:deep(.el-table__header) th { background-color: var(--el-fill-color-light) !important; color: var(--el-text-color-primary); font-weight: 600; }
.danger-item { color: var(--el-color-danger); &:hover { background-color: var(--el-color-danger-light-9); } }
</style>