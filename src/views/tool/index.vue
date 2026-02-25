<template>
  <div class="tool-page-wrapper gemini-theme">
    <LayoutContainer showCollapse class="tool-manage">
      
      <template #left>
        <div class="gemini-sidebar">
          <h4 class="sidebar-heading">工具箱</h4>
          
          <div class="create-section">
            <h5 class="section-sub-title">新建</h5>
            
            <div class="gemini-action-card orange-hover" @click="createTool">
              <div class="icon-skin orange-skin">
                <el-icon><Wrench /></el-icon>
              </div>
              <div class="action-info">
                <div class="title">自定义工具</div>
                <div class="desc">编写 Python 代码扩展能力</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>

            <div class="gemini-action-card gray-hover">
              <div class="icon-skin gray-skin">
                <el-icon><Download /></el-icon>
              </div>
              <div class="action-info">
                <div class="title">导入工具</div>
                <div class="desc">从社区或文件导入</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>
          </div>
          
          <div class="stats-section">
            <h5 class="section-sub-title">概览</h5>
            <div class="stats-grid">
              <div class="stat-box">
                <div class="stat-value orange-text">{{ total || 0 }}</div>
                <div class="stat-label">工具总数</div>
              </div>
              <div class="stat-box">
                <div class="stat-value blue-text">{{ activeCount }}</div>
                <div class="stat-label">已启用</div>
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
                我的工具
                <span v-if="total" class="count-badge">{{ total }}</span>
              </h2>
            </div>
            <div class="header-right">
              <el-tooltip content="刷新列表" placement="bottom">
                <div class="icon-btn" @click="refreshList">
                  <el-icon><Refresh /></el-icon>
                </div>
              </el-tooltip>
            </div>
          </div>
        </template>

        <template #search>
          <div class="gemini-search-bar">
            <div class="search-inputs">
              <el-icon class="search-icon"><Search /></el-icon>
              <el-input
                v-model="searchKeyword"
                class="search-input-field"
                placeholder="搜索工具名称或描述..."
                clearable
                @change="handleSearch"
              />
              <div class="divider"></div>
              <el-select 
                v-model="filterScope" 
                placeholder="适用范围" 
                class="filter-select" 
                clearable
                @change="handleSearch"
              >
                <el-option label="工作空间" value="WORKSPACE" />
                <el-option label="共享" value="SHARED" />
                <el-option label="内置" value="INTERNAL" />
              </el-select>
            </div>
          </div>
        </template>

        <div v-loading="loading" class="card-grid-container">
          <div v-if="toolList.length > 0" class="tool-grid">
            <div 
              v-for="item in toolList" 
              :key="item.id" 
              class="gemini-tool-card"
              @click="editTool(item)"
            >
              <div class="card-top">
                <div class="tool-icon-box">
                  <span class="emoji-icon" v-if="isEmoji(item.icon)">{{ item.icon }}</span>
                  <el-icon v-else><Tools /></el-icon>
                </div>
                <div class="status-indicator">
                   <span :class="['status-dot', item.is_active ? 'active' : 'inactive']"></span>
                   {{ item.is_active ? '启用' : '禁用' }}
                </div>
              </div>
              
              <div class="card-middle">
                <h3 class="tool-name">{{ item.name }}</h3>
                <p class="tool-desc">{{ item.desc || '暂无描述' }}</p>
              </div>

              <div class="card-bottom">
                <div class="tags-group">
                  <span class="scope-tag" :class="getScopeClass(item.scope)">
                    {{ getScopeText(item.scope) }}
                  </span>
                  <span v-if="item.label" class="label-tag">{{ item.label }}</span>
                </div>
                
                <div class="action-btn" @click.stop>
                  <el-dropdown trigger="click" @command="handleCommand">
                    <el-icon><MoreFilled /></el-icon>
                    <template #dropdown>
                      <el-dropdown-menu class="gemini-dropdown">
                        <el-dropdown-item :command="{ action: 'edit', item }">
                          <el-icon><Edit /></el-icon>编辑配置
                        </el-dropdown-item>
                        <el-dropdown-item :command="{ action: 'copy', item }">
                          <el-icon><CopyDocument /></el-icon>复制ID
                        </el-dropdown-item>
                        <el-dropdown-item :command="{ action: 'delete', item }" divided style="color: #F56C6C;">
                          <el-icon><Delete /></el-icon>删除工具
                        </el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
              </div>
            </div>
          </div>
          
          <el-empty v-else description="暂无工具，快去创建一个吧" :image-size="200" />
        </div>
      </ContentContainer>
    </LayoutContainer>

    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑工具' : '创建新工具'"
      width="850px"
      class="gemini-dialog"
      align-center
    >
      <el-form :model="toolForm" :rules="toolRules" ref="toolFormRef" label-position="top" class="tool-form">
        <el-row :gutter="20">
          <el-col :span="16">
            <el-form-item label="工具名称" prop="name">
              <el-input v-model="toolForm.name" placeholder="例如：天气查询助手" size="large" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="图标 (Emoji)" prop="icon">
              <el-input v-model="toolForm.icon" placeholder="例如：🌤️" size="large" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="功能描述" prop="desc">
          <el-input v-model="toolForm.desc" type="textarea" :rows="2" placeholder="简要描述该工具的功能和用途" />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="适用范围" prop="scope">
              <el-select v-model="toolForm.scope" style="width: 100%">
                <el-option label="工作空间 (Workspace)" value="WORKSPACE" />
                <el-option label="全局共享 (Shared)" value="SHARED" />
                <el-option label="系统内置 (Internal)" value="INTERNAL" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="标签" prop="label">
              <el-input v-model="toolForm.label" placeholder="例如：Search" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="状态">
               <div class="switch-wrapper">
                 <span class="switch-label">{{ toolForm.is_active ? '已启用' : '已停用' }}</span>
                 <el-switch v-model="toolForm.is_active" />
               </div>
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">Python 执行逻辑</el-divider>

        <el-form-item prop="code" class="code-editor-item">
          <div class="code-toolbar">
             <span class="lang-tag">Python 3</span>
             <div class="code-actions">
                <el-button link size="small" @click="checkSyntax" :loading="syntaxLoading">
                  <el-icon class="mr-1"><Check /></el-icon>语法检查
                </el-button>
                <el-button type="primary" link size="small" @click="debugCode" :loading="debugLoading">
                  <el-icon class="mr-1"><VideoPlay /></el-icon>运行调试
                </el-button>
             </div>
          </div>
          <el-input 
            v-model="toolForm.code" 
            type="textarea" 
            :rows="10"
            class="code-input"
            placeholder="def main(args): &#10;    # 在此处编写您的 Python 代码..." 
          />
        </el-form-item>

        <transition name="el-zoom-in-top">
          <div v-if="debugResult" class="debug-console">
            <div class="console-header" :class="debugResult.success ? 'success' : 'error'">
              <el-icon v-if="debugResult.success"><SuccessFilled /></el-icon>
              <el-icon v-else><WarningFilled /></el-icon>
              <span>{{ debugResult.success ? '执行成功' : '执行出错' }}</span>
              <el-button link class="close-console" @click="debugResult = null"><el-icon><Close /></el-icon></el-button>
            </div>
            <div class="console-body">
              <pre v-if="debugResult.output">{{ debugResult.output }}</pre>
              <pre v-if="debugResult.error" class="error-text">{{ debugResult.error }}</pre>
              <span v-if="!debugResult.output && !debugResult.error" class="empty-log">无输出</span>
            </div>
          </div>
        </transition>

      </el-form>
      
      <template #footer>
        <span class="dialog-footer">
          <el-button @click="dialogVisible = false" class="cancel-btn">取消</el-button>
          <el-button type="primary" @click="submitTool" :loading="submitLoading" class="submit-btn">
            {{ isEdit ? '保存更改' : '立即创建' }}
          </el-button>
        </span>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Plus, VideoPlay, Check, Setting, Search, Refresh, 
  ArrowRight, MoreFilled, Edit, Delete, CopyDocument,
   Download, Tools, SuccessFilled, WarningFilled, Close
} from '@element-plus/icons-vue'
import LayoutContainer from '@/components/layout-container/index.vue'
import ContentContainer from '@/components/content-container/index.vue'
import toolApi from '@/api/tool/tool'
import useStore from '@/stores'

const { user } = useStore()

// 状态管理
const loading = ref(false)
const submitLoading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const currentPage = ref(1)
const pageSize = ref(1000) // 加载全部工具，通过滚动查看
const total = ref(0)
const toolList = ref<any[]>([])
const toolFormRef = ref()
const searchKeyword = ref('')
const filterScope = ref('')

// 计算属性：统计启用数量
const activeCount = computed(() => {
  return toolList.value.filter(item => item.is_active).length
})

// 表单数据
const toolForm = ref({
  id: '',
  name: '',
  desc: '',
  icon: '',
  label: '',
  code: '',
  is_active: true,
  workspace_id: '',
  scope: 'WORKSPACE',
  tool_type: 'CUSTOM',
  input_field_list: [],
  init_field_list: [],
  init_params: null
})

const toolRules = {
  name: [{ required: true, message: '请输入工具名称', trigger: 'blur' }],
  desc: [{ required: true, message: '请输入工具描述', trigger: 'blur' }],
  code: [{ required: true, message: '代码不能为空', trigger: 'blur' }],
  scope: [{ required: true, message: '请选择范围', trigger: 'change' }]
}

// 调试状态
const debugLoading = ref(false)
const syntaxLoading = ref(false)
const debugResult = ref<any>(null)

onMounted(() => {
  getToolList()
})

// 获取列表
const getToolList = async () => {
  try {
    loading.value = true
    const params: any = {}
    if (searchKeyword.value) params.name = searchKeyword.value
    if (filterScope.value) params.scope = filterScope.value
    
    const response = await toolApi.getToolListPage(
      { current_page: currentPage.value, page_size: pageSize.value },
      params,
      loading
    )
    toolList.value = response.data.records || []
    total.value = response.data.total || 0
  } catch (error) {
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 搜索处理
const handleSearch = () => {
  currentPage.value = 1
  getToolList()
}

const refreshList = () => {
  searchKeyword.value = ''
  filterScope.value = ''
  getToolList()
}

// 判断是否为Emoji
const isEmoji = (str: string) => {
  const emojiRegex = /(\u00a9|\u00ae|[\u2000-\u3300]|\ud83c[\ud000-\udfff]|\ud83d[\ud000-\udfff]|\ud83e[\ud000-\udfff])/
  return emojiRegex.test(str)
}

// UI 辅助函数
const getScopeClass = (scope: string) => {
  const map: Record<string, string> = {
    'SHARED': 'tag-green',
    'WORKSPACE': 'tag-blue',
    'INTERNAL': 'tag-orange'
  }
  return map[scope] || 'tag-gray'
}

const getScopeText = (scope: string) => {
  const map: Record<string, string> = {
    'SHARED': '共享',
    'WORKSPACE': '工作空间',
    'INTERNAL': '内置'
  }
  return map[scope] || scope
}

// CRUD 操作
const createTool = () => {
  isEdit.value = false
  toolForm.value = {
    id: '',
    name: '',
    desc: '',
    icon: '⚡',
    label: '',
    code: 'def main(args):\n    return {"result": "Hello World"}',
    is_active: true,
    workspace_id: user.getWorkspaceId() || '',
    scope: 'WORKSPACE',
    tool_type: 'CUSTOM',
    input_field_list: [],
    init_field_list: [],
    init_params: null
  }
  debugResult.value = null
  dialogVisible.value = true
}

const editTool = (item: any) => {
  isEdit.value = true
  toolForm.value = JSON.parse(JSON.stringify(item)) // Deep copy
  debugResult.value = null
  dialogVisible.value = true
}

const handleCommand = (command: any) => {
  const { action, item } = command
  if (action === 'edit') editTool(item)
  if (action === 'delete') deleteTool(item)
  if (action === 'copy') {
    navigator.clipboard.writeText(item.id)
    ElMessage.success('工具ID已复制')
  }
}

const deleteTool = async (tool: any) => {
  try {
    await ElMessageBox.confirm(`确认删除工具 "${tool.name}"？此操作不可恢复。`, '删除警告', {
      type: 'warning',
      confirmButtonText: '删除',
      confirmButtonClass: 'el-button--danger'
    })
    await toolApi.delTool(tool.id)
    ElMessage.success('删除成功')
    getToolList()
  } catch(e) {}
}

const submitTool = async () => {
  if (!toolFormRef.value) return
  await toolFormRef.value.validate()
  
  submitLoading.value = true
  try {
    if (isEdit.value) {
      await toolApi.putTool(toolForm.value.id, toolForm.value)
      ElMessage.success('工具已更新')
    } else {
      await toolApi.postTool(toolForm.value)
      ElMessage.success('工具创建成功')
    }
    dialogVisible.value = false
    getToolList()
  } catch (e) {
    ElMessage.error('操作失败')
  } finally {
    submitLoading.value = false
  }
}

// 代码相关
const debugCode = async () => {
  if (!toolForm.value.code) return
  debugLoading.value = true
  debugResult.value = null
  try {
    const res = await toolApi.debugCode(toolForm.value.code)
    debugResult.value = res.data
  } catch (e: any) {
    debugResult.value = { success: false, error: e.message || '调试失败' }
  } finally {
    debugLoading.value = false
  }
}

const checkSyntax = async () => {
  if (!toolForm.value.code) return
  syntaxLoading.value = true
  try {
    const res = await toolApi.checkSyntax(toolForm.value.code)
    if(res.data.success) ElMessage.success('语法检查通过')
    else ElMessage.error(`语法错误: ${res.data.message}`)
  } catch (e) {
    ElMessage.error('检查失败')
  } finally {
    syntaxLoading.value = false
  }
}
</script>

<style lang="scss" scoped>
// 基础变量
$bg-color: #F8F9FA;
$card-bg: #FFFFFF;
$text-main: #1F2329;
$text-sub: #646A73;
$primary-orange: #FF9800;
$primary-blue: #3370FF;
$border-color: rgba(0,0,0,0.06);
$shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.03);
$shadow-hover: 0 12px 32px rgba(0, 0, 0, 0.08);
$radius-lg: 24px;
$radius-md: 16px;

.tool-page-wrapper {
  height: 100%;
  width: 100%;
  background-color: $bg-color;
  font-family: 'Inter', -apple-system, sans-serif;
}

// 侧边栏
.gemini-sidebar {
  padding: 24px 20px;
  height: 100%;
  box-sizing: border-box;
  background: #FFFFFF;
  border-right: 1px solid $border-color;

  .sidebar-heading {
    font-size: 20px;
    font-weight: 700;
    color: $text-main;
    margin: 0 0 32px 0;
  }

  .section-sub-title {
    font-size: 12px;
    font-weight: 600;
    color: #8F959E;
    margin-bottom: 16px;
    text-transform: uppercase;
  }

  .gemini-action-card {
    display: flex;
    align-items: center;
    padding: 16px;
    background: $bg-color;
    border-radius: $radius-md;
    margin-bottom: 16px;
    cursor: pointer;
    transition: all 0.3s ease;
    border: 1px solid transparent;

    .icon-skin {
      width: 40px;
      height: 40px;
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-right: 12px;
      font-size: 20px;
      
      &.orange-skin { background: #FFF3E0; color: #FF9800; }
      &.gray-skin { background: #F2F3F5; color: #8F959E; }
    }

    .action-info {
      flex: 1;
      .title { font-size: 14px; font-weight: 600; color: $text-main; }
      .desc { font-size: 12px; color: $text-sub; margin-top: 2px; }
    }

    .arrow { opacity: 0; transform: translateX(-5px); transition: all 0.3s; color: $text-sub; }

    &:hover {
      background: #FFFFFF;
      box-shadow: $shadow-sm;
      .arrow { opacity: 1; transform: translateX(0); }
      &.orange-hover { border-color: rgba(255, 152, 0, 0.2); }
      &.gray-hover { border-color: rgba(0,0,0,0.1); }
    }
  }

  .stats-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    
    .stat-box {
      background: $bg-color;
      padding: 16px;
      border-radius: $radius-md;
      text-align: center;
      .stat-value {
        font-size: 20px;
        font-weight: 700;
        margin-bottom: 4px;
        &.orange-text { color: $primary-orange; }
        &.blue-text { color: $primary-blue; }
      }
      .stat-label { font-size: 12px; color: $text-sub; }
    }
  }
}

// 主内容区
.gemini-content {
  padding: 0 32px 32px 32px;

  .gemini-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 32px 0 24px 0;
    
    .page-title {
      font-size: 24px;
      font-weight: 700;
      color: $text-main;
      margin: 0;
      display: flex;
      align-items: center;
      .count-badge {
        background: #FFF3E0;
        color: $primary-orange;
        font-size: 12px;
        padding: 2px 8px;
        border-radius: 10px;
        margin-left: 8px;
      }
    }
    
    .icon-btn {
      width: 40px;
      height: 40px;
      border-radius: 50%;
      background: #FFFFFF;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      box-shadow: $shadow-sm;
      transition: all 0.3s;
      &:hover { transform: translateY(-2px); color: $primary-blue; }
    }
  }

  .gemini-search-bar {
    background: #FFFFFF;
    border-radius: 100px;
    padding: 6px 20px;
    box-shadow: $shadow-sm;
    margin-bottom: 32px;
    max-width: 600px;
    border: 1px solid rgba(0,0,0,0.02);

    .search-inputs {
      display: flex;
      align-items: center;
      height: 40px;
      
      .search-icon { font-size: 18px; color: #8F959E; margin-right: 8px; }
      
      .search-input-field {
        flex: 1;
        :deep(.el-input__wrapper) { box-shadow: none !important; padding: 0; background: transparent; }
      }
      
      .divider { width: 1px; height: 20px; background: #EDEEF0; margin: 0 16px; }
      
      .filter-select {
        width: 120px;
        :deep(.el-input__wrapper) { box-shadow: none !important; padding: 0; }
      }
    }
  }

  // Grid 布局
  .tool-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 24px;
    padding-bottom: 24px;
  }

  // 工具卡片
  .gemini-tool-card {
    background: #FFFFFF;
    border-radius: $radius-lg;
    padding: 24px;
    border: 1px solid rgba(0,0,0,0.02);
    box-shadow: $shadow-sm;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    cursor: pointer;
    display: flex;
    flex-direction: column;
    min-height: 180px;

    &:hover {
      transform: translateY(-6px);
      box-shadow: $shadow-hover;
      .card-top .tool-icon-box { transform: scale(1.05); }
    }

    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 16px;

      .tool-icon-box {
        width: 52px;
        height: 52px;
        border-radius: 16px;
        background: linear-gradient(135deg, #FFF8E1 0%, #FFF3E0 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 26px;
        color: #FF9800;
        transition: transform 0.3s;
      }

      .status-indicator {
        font-size: 12px;
        color: $text-sub;
        display: flex;
        align-items: center;
        background: #F8F9FA;
        padding: 4px 10px;
        border-radius: 20px;
        
        .status-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          margin-right: 6px;
          &.active { background: #4CAF50; box-shadow: 0 0 0 2px rgba(76, 175, 80, 0.2); }
          &.inactive { background: #F56C6C; }
        }
      }
    }

    .card-middle {
      flex: 1;
      .tool-name { font-size: 17px; font-weight: 700; color: $text-main; margin: 0 0 8px 0; }
      .tool-desc { font-size: 13px; color: $text-sub; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; margin: 0; }
    }

    .card-bottom {
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      margin-top: 16px;
      border-top: 1px solid #F5F6F7;
      padding-top: 12px;

      .tags-group {
        display: flex;
        gap: 8px;
        
        .scope-tag {
          font-size: 11px;
          padding: 3px 8px;
          border-radius: 6px;
          font-weight: 600;
          &.tag-green { background: #E8F5E9; color: #4CAF50; }
          &.tag-blue { background: #E3F2FD; color: #2196F3; }
          &.tag-orange { background: #FFF3E0; color: #FF9800; }
          &.tag-gray { background: #F5F5F5; color: #9E9E9E; }
        }
        
        .label-tag {
           font-size: 11px;
           background: #F2F3F5;
           color: $text-sub;
           padding: 3px 8px;
           border-radius: 6px;
        }
      }
    }
  }
}

// 弹窗样式定制
:global(.gemini-dialog) {
  border-radius: 20px !important;
  overflow: hidden;
  
  .el-dialog__header {
    padding: 24px;
    margin: 0;
    border-bottom: 1px solid #F2F3F5;
    .el-dialog__title { font-weight: 700; }
  }
  
  .el-dialog__body { padding: 24px; }
  
  .el-dialog__footer {
    padding: 16px 24px;
    background: #F8F9FA;
    border-top: 1px solid #F2F3F5;
  }
}

.tool-form {
  .switch-wrapper {
    display: flex;
    align-items: center;
    gap: 12px;
    height: 32px;
    .switch-label { font-size: 13px; color: $text-sub; }
  }

  .code-editor-item {
    background: #1e1e1e;
    border-radius: 8px;
    padding: 0;
    overflow: hidden;
    border: 1px solid #333;

    :deep(.el-form-item__content) { line-height: 1; }

    .code-toolbar {
      background: #2d2d2d;
      padding: 8px 16px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid #333;
      
      .lang-tag { color: #9cdcfe; font-size: 12px; font-weight: 600; font-family: monospace; }
      
      .code-actions {
         .el-button { color: #ccc; &:hover { color: #fff; } }
      }
    }

    .code-input {
      :deep(.el-textarea__inner) {
        background: #1e1e1e;
        color: #d4d4d4;
        border: none;
        box-shadow: none;
        font-family: 'Consolas', 'Monaco', monospace;
        font-size: 14px;
        line-height: 1.5;
        padding: 16px;
        &::placeholder { color: #555; }
      }
    }
  }

  .debug-console {
    margin-top: 16px;
    border-radius: 8px;
    border: 1px solid #E4E7ED;
    overflow: hidden;
    
    .console-header {
      padding: 8px 12px;
      font-size: 13px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 6px;
      
      &.success { background: #F0F9EB; color: #67C23A; }
      &.error { background: #FEF0F0; color: #F56C6C; }
      
      .close-console { margin-left: auto; color: inherit; }
    }
    
    .console-body {
      background: #FAFAFA;
      padding: 12px;
      max-height: 150px;
      overflow-y: auto;
      
      pre { margin: 0; font-size: 12px; font-family: monospace; white-space: pre-wrap; word-break: break-all; color: #333; }
      .error-text { color: #F56C6C; }
      .empty-log { color: #909399; font-size: 12px; font-style: italic; }
    }
  }
}

// 覆盖 Element 下拉菜单
:global(.gemini-dropdown) {
  border-radius: 12px !important;
  padding: 6px !important;
  box-shadow: 0 10px 30px rgba(0,0,0,0.1) !important;
  border: none !important;
  
  .el-dropdown-menu__item {
    border-radius: 8px;
    margin: 2px 0;
    padding: 8px 16px;
    &:hover { background: #F5F7FA; color: $primary-blue; }
  }
}
</style>