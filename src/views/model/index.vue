<template>
  <div class="model-page-wrapper gemini-theme">
    <LayoutContainer showCollapse class="model-manage">
      
      <template #left>
        <div class="gemini-sidebar">
          <h4 class="sidebar-heading">模型中心</h4>
          
          <div class="sidebar-group">
            <h5 class="group-title">配置与接入</h5>
            
            <div class="gemini-action-card purple-hover mb-12" @click="openOneApiDialog">
              <div class="card-icon-wrapper">
                <div class="icon-skin purple-skin">
                  <el-icon><Connection /></el-icon>
                </div>
              </div>
              <div class="action-info">
                <div class="title-row">
                  <span class="title">网关配置</span>
                  <span class="status-dot" :class="oneApiConfig?.base_url ? 'active' : ''" :title="oneApiConfig?.base_url ? '已连接' : '未配置'"></span>
                </div>
                <div class="desc">OneAPI 统一接口设置</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>

            <div class="gemini-action-card purple-hover" @click="createModel">
              <div class="card-icon-wrapper">
                <div class="icon-skin purple-skin">
                  <el-icon><Plus /></el-icon>
                </div>
              </div>
              <div class="action-info">
                <div class="title">接入模型</div>
                <div class="desc">添加 LLM 或 向量模型</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>
          </div>

          <div class="sidebar-overview mt-auto">
            <h5 class="group-title">数据概览</h5>
            <div class="mini-stats-grid">
              
              <div class="mini-stat-card">
                <div class="stat-num">{{ total || 0 }}</div>
                <div class="stat-label">模型总数</div>
              </div>

              <div class="mini-stat-card">
                <div class="stat-num text-green">{{ successCount }}</div>
                <div class="stat-label">正常运行</div>
              </div>

              <div class="mini-stat-card">
                <div class="stat-num text-purple">{{ llmCount }}</div>
                <div class="stat-label">LLM模型</div>
              </div>

              <div class="mini-stat-card">
                <div class="stat-num text-orange">{{ embeddingCount }}</div>
                <div class="stat-label">向量向量</div>
              </div>

            </div>
          </div>
          </div>
      </template>

      <ContentContainer class="gemini-content">
        <template #header>
          <div class="gemini-header">
            <div class="header-left">
              <h2 class="page-title">
                我的模型
                <span v-if="total" class="count-badge">{{ total }}</span>
              </h2>
            </div>
            <div class="header-right">
              <div class="icon-btn" @click="refreshList">
                <el-icon><Refresh /></el-icon>
              </div>
            </div>
          </div>
        </template>

        <template #search>
          <div class="gemini-search-bar">
            <div class="search-inputs">
              <el-icon class="search-icon"><Search /></el-icon>
              <el-input v-model="searchKeyword" class="search-input-field" placeholder="搜索模型..." clearable @change="handleSearch" />
              <div class="divider"></div>
              <el-select v-model="filterType" placeholder="全部类型" class="filter-select" clearable @change="handleSearch">
                <el-option label="大语言模型 (LLM)" value="LLM" />
                <el-option label="向量模型 (Embedding)" value="EMBEDDING" />
              </el-select>
            </div>
          </div>
        </template>

        <div v-loading="loading" class="card-grid-container">
          <div v-if="modelList.length > 0" class="model-grid">
            <div v-for="item in modelList" :key="item.id" class="gemini-model-card" @click="editModel(item)">
              <div class="card-top">
                <div class="provider-badge">
                  <span class="dot" :class="getProviderColor(item.provider)"></span>{{ item.provider }}
                </div>
                <div class="type-badge" :class="item.model_type.toLowerCase()">{{ getModelTypeName(item.model_type) }}</div>
              </div>
              <div class="card-middle">
                <div class="icon-box">
                   <el-icon v-if="item.model_type === 'LLM'"><ChatDotRound /></el-icon>
                   <el-icon v-else-if="item.model_type === 'EMBEDDING'"><Operation /></el-icon>
                   <el-icon v-else><Cpu /></el-icon>
                </div>
                <div class="info-box">
                  <h3 class="model-name">{{ item.name }}</h3>
                  <p class="real-name">{{ item.model_name }}</p>
                </div>
              </div>
              <div class="card-bottom">
                <div class="status-text" :class="item.status === 'SUCCESS' ? 'text-green' : 'text-red'">
                  <el-icon><CircleCheckFilled v-if="item.status === 'SUCCESS'" /><CircleCloseFilled v-else /></el-icon>
                  {{ getStatusName(item.status) }}
                </div>
                <div class="action-btn" @click.stop>
                  <el-dropdown trigger="click" @command="handleCommand" popper-class="gemini-dropdown">
                    <div class="more-icon"><el-icon><MoreFilled /></el-icon></div>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item :command="{ action: 'edit', item }"><el-icon><Edit /></el-icon>编辑</el-dropdown-item>
                        <el-dropdown-item :command="{ action: 'test', item }"><el-icon><VideoPlay /></el-icon>测试</el-dropdown-item>
                        <el-dropdown-item :command="{ action: 'delete', item }" divided style="color:#F56C6C"><el-icon><Delete /></el-icon>删除</el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无模型" :image-size="160" />
        </div>
      </ContentContainer>
    </LayoutContainer>

    <el-dialog v-model="oneApiDialogVisible" title="网关配置" width="480px" class="gemini-dialog config-dialog" align-center>
      <div class="dialog-card-content">
        <div class="card-header-visual">
          <div class="icon-circle"><el-icon><Connection /></el-icon></div>
          <div class="header-text">
            <h4>OneAPI 网关</h4>
            <p>配置统一的模型接口服务地址</p>
          </div>
        </div>
        
        <div class="form-container">
          <div class="form-group">
            <label>服务地址 (Base URL)</label>
            <el-input v-model="oneApiForm.base_url" placeholder="例如: http://localhost:3000" size="large">
              <template #prefix><el-icon><Link /></el-icon></template>
            </el-input>
          </div>
          <div class="form-group">
            <label>API Key</label>
            <el-input v-model="oneApiForm.api_key" type="password" placeholder="sk-..." show-password size="large">
              <template #prefix><el-icon><Key /></el-icon></template>
            </el-input>
          </div>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer-row">
          <el-button @click="testOneApi" :loading="oneApiTestLoading" class="flex-1" icon="VideoPlay">测试连接</el-button>
          <el-button type="primary" @click="saveOneApiConfig" :loading="oneApiSaveLoading" class="flex-1" icon="Check">保存配置</el-button>
        </div>
      </template>
    </el-dialog>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑模型' : '接入新模型'" width="600px" class="gemini-dialog model-dialog" align-center>
      <el-form :model="modelForm" :rules="modelRules" ref="modelFormRef" label-position="top">
        
        <div class="dialog-section-card mb-16">
          <div class="section-title">基础信息</div>
          <el-form-item label="模型显示名称" prop="name" class="mb-0">
            <el-input v-model="modelForm.name" placeholder="例如：我的 GPT-4" size="large" />
          </el-form-item>
        </div>

        <div class="dialog-section-card">
          <div class="section-title">参数配置</div>
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item label="提供商" prop="provider">
                <el-select v-model="modelForm.provider" placeholder="选择提供商" class="w-full" size="large" @change="handleProviderChange">
                  <el-option v-for="p in providers" :key="p.code" :label="p.name" :value="p.code" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="模型类型" prop="model_type">
                <el-select v-model="modelForm.model_type" placeholder="选择类型" class="w-full" size="large" @change="handleModelTypeChange">
                  <el-option v-for="t in modelTypes" :key="t.type" :label="t.name" :value="t.type" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
          
          <el-form-item label="模型 ID" prop="model_name">
            <el-select 
              v-model="modelForm.model_name" 
              placeholder="选择或输入模型ID" 
              filterable allow-create 
              class="w-full" size="large"
            >
              <el-option v-for="m in providerModels" :key="m.name" :label="m.name" :value="m.name">
                <div class="flex-row-between">
                  <span>{{ m.name }}</span>
                  <span class="sub-text">{{ m.description }}</span>
                </div>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="认证鉴权 (JSON)" prop="credential">
            <el-input 
              v-model="modelForm.credential" 
              type="textarea" 
              :rows="3" 
              placeholder='{"api_key": "..."}' 
              class="code-input"
            />
          </el-form-item>
        </div>
      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false" size="large">取消</el-button>
          <el-button type="primary" @click="submitModel" :loading="submitLoading" size="large">
            {{ isEdit ? '保存更改' : '确认接入' }}
          </el-button>
        </span>
      </template>
    </el-dialog>

    <el-dialog v-model="testDialogVisible" title="在线测试" width="600px" class="gemini-dialog" align-center>
      <div v-if="currentTestModel" class="test-wrapper">
         <div class="test-header-badge">
           <span class="badge provider">{{ currentTestModel.provider }}</span>
           <span class="badge model">{{ currentTestModel.model_name }}</span>
         </div>
         <el-input v-model="testMessage" type="textarea" :rows="4" placeholder="输入测试内容..." class="mb-16 test-input" />
         <div class="text-right">
            <el-button type="primary" :loading="testLoading" @click="runTest" round icon="VideoPlay">运行测试</el-button>
         </div>
         <div v-if="testResult" class="result-box mt-16" :class="testResult.status">
            <div class="res-status">{{ testResult.status === 'success' ? '调用成功' : '调用失败' }}</div>
            <div class="res-body">{{ testResult.response || testResult.error }}</div>
         </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Connection, Link, Key, Plus, ArrowRight, Refresh, Search, 
  ChatDotRound, Operation, Edit, VideoPlay, Delete, MoreFilled,
  CircleCheckFilled, CircleCloseFilled, Cpu
} from '@element-plus/icons-vue'
import LayoutContainer from '@/components/layout-container/index.vue'
import ContentContainer from '@/components/content-container/index.vue'
import modelApi from '@/api/model/model'
import providerApi from '@/api/model/provider'

// --- 状态定义 ---
const loading = ref(false)
const modelList = ref<any[]>([])
const total = ref(0)
// 统计计算属性
const llmCount = computed(() => modelList.value.filter(m => m.model_type === 'LLM').length)
const embeddingCount = computed(() => modelList.value.filter(m => m.model_type === 'EMBEDDING').length)
const successCount = computed(() => modelList.value.filter(m => m.status === 'SUCCESS').length)

const searchKeyword = ref('')
const filterType = ref('')

// OneAPI 相关
const oneApiDialogVisible = ref(false)
const oneApiConfig = ref<any>(null)
const oneApiForm = reactive({ base_url: '', api_key: '' })
const oneApiTestLoading = ref(false)
const oneApiSaveLoading = ref(false)

// 模型编辑相关
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitLoading = ref(false)
const modelFormRef = ref()
const modelForm = reactive({ name: '', provider: '', model_type: '', model_name: '', credential: '' })
const modelRules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  provider: [{ required: true, message: '必选', trigger: 'change' }],
  model_type: [{ required: true, message: '必选', trigger: 'change' }],
  model_name: [{ required: true, message: '必选', trigger: 'change' }]
}

// 辅助数据
const providers = ref<any[]>([])
const modelTypes = ref<any[]>([])
const providerModels = ref<any[]>([])
const currentModel = ref<any>(null)

// 测试相关
const testDialogVisible = ref(false)
const currentTestModel = ref<any>(null)
const testMessage = ref('')
const testLoading = ref(false)
const testResult = ref<any>(null)

// --- 方法 ---
onMounted(() => {
  getModelList()
  loadOneApiConfig()
  getProviders()
  getModelTypes()
})

const getModelList = async () => {
  loading.value = true
  try {
    const res = await modelApi.getModelList({ current_page: 1, page_size: 100, keyword: searchKeyword.value, model_type: filterType.value } as any)
    modelList.value = res.data.records || []
    total.value = res.data.total || 0
  } finally { loading.value = false }
}

const handleSearch = getModelList
const refreshList = () => { searchKeyword.value = ''; filterType.value = ''; getModelList() }

// OneAPI
const loadOneApiConfig = async () => {
  try {
    const res = await providerApi.getOneApiConfig()
    oneApiConfig.value = res?.data
  } catch {}
}
const openOneApiDialog = () => {
  if (oneApiConfig.value) {
    oneApiForm.base_url = oneApiConfig.value.base_url
    oneApiForm.api_key = ''
  }
  oneApiDialogVisible.value = true
}
const saveOneApiConfig = async () => {
  oneApiSaveLoading.value = true
  try {
    const res = await providerApi.putOneApiConfig({ base_url: oneApiForm.base_url, api_key: oneApiForm.api_key || undefined }, oneApiSaveLoading)
    oneApiConfig.value = res.data
    ElMessage.success('保存成功')
    oneApiDialogVisible.value = false
  } catch(e:any) { ElMessage.error(e.message) }
  finally { oneApiSaveLoading.value = false }
}
const testOneApi = async () => {
  oneApiTestLoading.value = true
  try {
    const res = await providerApi.testOneApiConnection(oneApiForm, oneApiTestLoading)
    res?.data?.ok ? ElMessage.success('连接成功') : ElMessage.warning('连接失败')
  } catch { ElMessage.error('测试失败') }
  finally { oneApiTestLoading.value = false }
}

// 模型操作
const createModel = () => {
  isEdit.value = false
  modelForm.name = ''; modelForm.provider = ''; modelForm.model_type = ''; modelForm.model_name = ''; modelForm.credential = ''
  dialogVisible.value = true
}
const editModel = (item: any) => {
  isEdit.value = true
  currentModel.value = item
  Object.assign(modelForm, item)
  handleProviderChange(item.provider) // 触发联动
  dialogVisible.value = true
}
const submitModel = async () => {
  if (!modelFormRef.value) return
  await modelFormRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) await modelApi.updateModel(currentModel.value.id, modelForm)
    else await modelApi.createModel(modelForm)
    ElMessage.success('操作成功')
    dialogVisible.value = false
    getModelList()
  } finally { submitLoading.value = false }
}
const handleCommand = ({action, item}: any) => {
  if (action === 'edit') editModel(item)
  if (action === 'test') { currentTestModel.value = item; testMessage.value = ''; testResult.value = null; testDialogVisible.value = true }
  if (action === 'delete') {
    ElMessageBox.confirm(`删除 ${item.name}?`, '确认', { type: 'warning' }).then(async () => {
      await modelApi.deleteModel(item.id)
      getModelList()
    })
  }
}

// 辅助联动
const getProviders = async () => { providers.value = (await providerApi.getProviders()).data }
const getModelTypes = async (p?: string) => { modelTypes.value = (await providerApi.getModelTypes(p ? {provider: p} : {})).data }
const handleProviderChange = (val: string) => { getModelTypes(val) }
const handleModelTypeChange = (val: string) => {
  if(modelForm.provider) providerApi.getProviderModelList({provider: modelForm.provider, model_type: val}).then(res => providerModels.value = res.data)
}
const runTest = async () => {
  testLoading.value = true
  try {
    const res = await modelApi.testModel(currentTestModel.value.id, {message: testMessage.value})
    testResult.value = res.data
  } catch(e:any) { testResult.value = {status:'error', error: e.message} }
  finally { testLoading.value = false }
}

// UI Helpers
const getProviderColor = (p:string) => (p==='OpenAI'?'bg-green':p==='Ollama'?'bg-orange':'bg-purple')
const getModelTypeName = (t:string) => ({LLM:'对话',EMBEDDING:'向量'}[t]||t)
const getStatusName = (s:string) => (s==='SUCCESS'?'正常':'异常')
</script>

<style lang="scss" scoped>
$bg-color: #F8F9FA;
$primary-purple: #9C27B0;
$text-main: #1F2329;
$text-sub: #646A73;
$radius-md: 16px;
$radius-lg: 24px;
$shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.03);
$shadow-hover: 0 8px 24px rgba(156, 39, 176, 0.12);

.model-page-wrapper {
  background: $bg-color; height: 100%; width: 100%;
}

// 侧边栏样式
.gemini-sidebar {
  padding: 24px 20px; height: 100%; display: flex; flex-direction: column; background: #FFF; border-right: 1px solid rgba(0,0,0,0.04); box-sizing: border-box;
  
  .sidebar-heading { font-size: 20px; font-weight: 700; color: $text-main; margin: 0 0 24px 0; }
  .group-title { font-size: 12px; font-weight: 600; color: #8F959E; margin-bottom: 12px; text-transform: uppercase; }

  .gemini-action-card {
    display: flex; align-items: center; padding: 12px; background: $bg-color; border-radius: $radius-md; cursor: pointer; transition: all 0.3s; border: 1px solid transparent;
    .card-icon-wrapper { margin-right: 12px; .icon-skin { width: 40px; height: 40px; background: #F3E5F5; color: $primary-purple; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 20px; } }
    .action-info { flex: 1; overflow: hidden; .title-row { display: flex; align-items: center; gap: 6px; .title { font-size: 14px; font-weight: 600; } .status-dot { width: 6px; height: 6px; border-radius: 50%; background: #E0E0E0; &.active { background: #4CAF50; box-shadow: 0 0 0 2px rgba(76,175,80,0.2); } } } .desc { font-size: 11px; color: $text-sub; margin-top: 2px; } }
    .arrow { opacity: 0; transform: translateX(-5px); transition: all 0.3s; color: $text-sub; }
    &:hover { background: #FFF; box-shadow: $shadow-sm; border-color: rgba(156,39,176,0.1); .arrow { opacity: 1; transform: translateX(0); } }
  }

  // --- 侧边栏 2x2 网格概览样式 (纯数据版) ---
  .sidebar-overview {
    .mini-stats-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      
      .mini-stat-card {
        background: #F8F9FA; 
        border-radius: 12px; 
        padding: 16px 8px; 
        display: flex; 
        flex-direction: column; 
        align-items: center; 
        justify-content: center;
        border: 1px solid rgba(0,0,0,0.02);
        
        // 移除 hover 交互
        
        .stat-num { 
          font-size: 20px; 
          font-weight: 700; 
          color: $text-main; 
          line-height: 1.2; 
          margin-bottom: 4px;
          font-family: 'DIN Alternate', 'Roboto', sans-serif;
          
          &.text-green { color: #4CAF50; }
          &.text-purple { color: #9C27B0; }
          &.text-orange { color: #FF9800; }
        }
        
        .stat-label { 
          font-size: 11px; 
          color: $text-sub; 
          opacity: 0.8;
        }
      }
    }
  }
}

// 主内容区样式
.gemini-content {
  padding: 0 32px 32px;
  .gemini-header { display: flex; justify-content: space-between; padding: 32px 0 24px; .page-title { font-size: 24px; font-weight: 700; .count-badge { background: #F3E5F5; color: $primary-purple; font-size: 12px; padding: 2px 8px; border-radius: 10px; margin-left: 8px; vertical-align: middle; } } .icon-btn { width: 40px; height: 40px; background: #FFF; border-radius: 50%; display: flex; align-items: center; justify-content: center; cursor: pointer; box-shadow: $shadow-sm; &:hover { color: $primary-purple; } } }
  
  .gemini-search-bar { background: #FFF; border-radius: 100px; padding: 6px 20px; box-shadow: $shadow-sm; margin-bottom: 32px; max-width: 600px; .search-inputs { display: flex; align-items: center; height: 40px; .search-input-field { flex: 1; :deep(.el-input__wrapper) { box-shadow: none; } } .divider { width: 1px; height: 20px; background: #EEE; margin: 0 16px; } .filter-select { width: 140px; :deep(.el-input__wrapper) { box-shadow: none; } } } }
  
  .model-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 24px;
    .gemini-model-card {
      background: #FFF; border-radius: 20px; padding: 20px; border: 1px solid rgba(0,0,0,0.02); box-shadow: $shadow-sm; cursor: pointer; transition: all 0.3s;
      &:hover { transform: translateY(-4px); box-shadow: $shadow-hover; }
      .card-top { display: flex; justify-content: space-between; margin-bottom: 16px; .provider-badge { font-size: 12px; font-weight: 600; display: flex; align-items: center; gap: 6px; .dot { width: 6px; height: 6px; border-radius: 50%; &.bg-green{background:#4CAF50;} &.bg-orange{background:#FF9800;} &.bg-purple{background:#9C27B0;} } } .type-badge { font-size: 11px; padding: 2px 8px; border-radius: 6px; background: #F5F5F5; &.llm { background: #E3F2FD; color: #2196F3; } &.embedding { background: #E8F5E9; color: #4CAF50; } } }
      .card-middle { display: flex; align-items: center; margin-bottom: 20px; .icon-box { width: 44px; height: 44px; background: #F8F9FA; border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 22px; color: $text-main; margin-right: 12px; } .info-box { overflow: hidden; .model-name { font-size: 15px; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin: 0 0 2px; } .real-name { font-size: 12px; color: $text-sub; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin: 0; } } }
      .card-bottom { display: flex; justify-content: space-between; align-items: center; border-top: 1px solid #F8F9FA; padding-top: 12px; .status-text { font-size: 12px; display: flex; align-items: center; gap: 4px; &.text-green{color:#4CAF50;} &.text-red{color:#F56C6C;} } .more-icon { color: $text-sub; &:hover { color: $primary-purple; } } }
    }
  }
}

// 通用弹窗样式
:global(.gemini-dialog) {
  border-radius: 20px !important; overflow: hidden;
  .el-dialog__header { padding: 20px 24px; border-bottom: 1px solid #F5F7FA; margin: 0; .el-dialog__title { font-weight: 700; font-size: 16px; } }
  .el-dialog__body { padding: 24px; background: #FFF; }
  .el-dialog__footer { padding: 16px 24px; background: #F8F9FA; border-top: 1px solid #F5F7FA; }
}

// 1. OneAPI 弹窗内部样式
.dialog-card-content {
  .card-header-visual {
    display: flex; align-items: center; margin-bottom: 24px;
    .icon-circle { width: 48px; height: 48px; background: #F3E5F5; border-radius: 50%; color: $primary-purple; font-size: 24px; display: flex; align-items: center; justify-content: center; margin-right: 16px; }
    .header-text { h4 { margin: 0 0 4px; font-size: 16px; } p { margin: 0; font-size: 13px; color: $text-sub; } }
  }
  .form-group { margin-bottom: 16px; label { display: block; font-size: 13px; font-weight: 600; margin-bottom: 8px; color: $text-main; } }
}
.dialog-footer-row { display: flex; gap: 12px; }

// 2. 添加模型弹窗样式
.model-dialog {
  .dialog-section-card {
    background: #F8F9FA; border-radius: 12px; padding: 16px; border: 1px solid rgba(0,0,0,0.03);
    .section-title { font-size: 12px; font-weight: 700; color: $text-sub; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.5px; }
    .code-input :deep(.el-textarea__inner) { font-family: monospace; font-size: 12px; }
  }
  .flex-row-between { display: flex; justify-content: space-between; align-items: center; width: 100%; .sub-text { font-size: 12px; color: #999; } }
}

// 3. 测试弹窗样式
.test-wrapper {
  .test-header-badge { margin-bottom: 16px; display: flex; gap: 8px; .badge { font-size: 12px; padding: 2px 8px; border-radius: 4px; font-weight: 600; &.provider { background: #F0F0F0; } &.model { background: #E3F2FD; color: #2196F3; } } }
  .result-box { padding: 12px; border-radius: 8px; &.success { background: #F0F9EB; color: #67C23A; } &.error { background: #FEF0F0; color: #F56C6C; } .res-status { font-weight: 700; margin-bottom: 4px; } .res-body { font-size: 13px; line-height: 1.5; color: #333; } }
}

// 覆盖 Element 下拉
:global(.gemini-dropdown) {
  border-radius: 12px !important; padding: 4px !important; border: none !important; box-shadow: 0 8px 24px rgba(0,0,0,0.12) !important;
  .el-dropdown-menu__item { border-radius: 8px; margin: 2px 0; padding: 8px 12px; &:hover { background: #F3E5F5; color: $primary-purple; } }
}
</style>