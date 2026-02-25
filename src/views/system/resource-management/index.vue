<template>
  <div class="gemini-container">
    <div class="page-header">
      <h2 class="page-title">资源管理</h2>
      <p class="page-subtitle">集中调度应用、知识库与模型资产</p>
    </div>
    
    <div class="main-content">
      <div class="gemini-tabs">
         <div 
           v-for="tab in ['application', 'knowledge', 'tool', 'model']" 
           :key="tab"
           class="tab-item"
           :class="{ active: activeTab === tab }"
           @click="activeTab = tab"
         >
            {{ tab === 'application' ? '应用' : tab === 'knowledge' ? '知识库' : tab === 'tool' ? '工具' : '模型' }}
         </div>
      </div>

      <transition name="el-fade-in-linear" mode="out-in">
        <el-card class="gemini-content-card" shadow="never" :key="activeTab">
          <div class="card-top-bar">
            <div class="bar-info">
               <h3>{{ activeTab === 'application' ? '应用列表' : activeTab === 'knowledge' ? '知识库列表' : activeTab === 'tool' ? '工具列表' : '模型列表' }}</h3>
            </div>
            <el-button type="primary" class="create-btn" @click="createResource(activeTab)">
              <el-icon class="mr-1"><Plus /></el-icon> 新建资源
            </el-button>
          </div>
          
          <el-table 
            :data="currentList" 
            style="width: 100%" 
            v-loading="loading"
            class="resource-table"
          >
            <el-table-column prop="name" :label="`${activeTab === 'application' ? '应用' : '资源'}名称`">
              <template #default="scope">
                <span class="font-bold">{{ scope.row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="type" label="类型">
               <template #default="scope">
                 <el-tag size="small" type="info" effect="plain" round>{{ scope.row.type }}</el-tag>
               </template>
            </el-table-column>
            <el-table-column prop="status" label="状态">
               <template #default="scope">
                 <span class="status-dot" :class="scope.row.status === 'active' ? 'bg-green' : 'bg-gray'"></span>
                 {{ scope.row.status }}
               </template>
            </el-table-column>
            <el-table-column prop="create_time" label="创建时间" class-name="text-gray" />
            <el-table-column label="操作" width="180" align="right">
              <template #default="scope">
                <el-button link type="primary" @click="editResource(activeTab, scope.row)">编辑</el-button>
                <el-button link type="danger" @click="deleteResource(activeTab, scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue' // Added computed
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import axios from 'axios'

const activeTab = ref('application')

// 响应式数据
const applicationList = ref([])
const knowledgeList = ref([])
const toolList = ref([])
const modelList = ref([])
const loading = ref(false)

// Computed property for easier template rendering
const currentList = computed(() => {
  switch (activeTab.value) {
    case 'application': return applicationList.value
    case 'knowledge': return knowledgeList.value
    case 'tool': return toolList.value
    case 'model': return modelList.value
    default: return []
  }
})

// 获取应用资源列表
const getApplicationResources = async () => {
  try {
    const response = await axios.get('/admin/api/system/resource/application')
    applicationList.value = response.data.data
  } catch (error) {
    console.error('获取应用资源失败:', error)
    ElMessage.error('获取应用资源失败')
  }
}

// 获取知识库资源列表
const getKnowledgeResources = async () => {
  try {
    const response = await axios.get('/admin/api/system/resource/knowledge')
    knowledgeList.value = response.data.data
  } catch (error) {
    console.error('获取知识库资源失败:', error)
    ElMessage.error('获取知识库资源失败')
  }
}

// 获取工具资源列表
const getToolResources = async () => {
  try {
    const response = await axios.get('/admin/api/system/resource/tool')
    toolList.value = response.data.data
  } catch (error) {
    console.error('获取工具资源失败:', error)
    ElMessage.error('获取工具资源失败')
  }
}

// 获取模型资源列表
const getModelResources = async () => {
  try {
    const response = await axios.get('/admin/api/system/resource/model')
    modelList.value = response.data.data
  } catch (error) {
    console.error('获取模型资源失败:', error)
    ElMessage.error('获取模型资源失败')
  }
}

// 初始化数据
const initData = async () => {
  loading.value = true
  try {
    await Promise.all([
      getApplicationResources(),
      getKnowledgeResources(),
      getToolResources(),
      getModelResources()
    ])
  } finally {
    loading.value = false
  }
}

const createResource = (type: string) => {
  console.log('创建资源:', type)
  ElMessage.info(`创建${type}资源功能待实现`)
}

const editResource = (type: string, resource: any) => {
  console.log('编辑资源:', type, resource)
  ElMessage.info(`编辑${type}资源功能待实现`)
}

const deleteResource = (type: string, resource: any) => {
  console.log('删除资源:', type, resource)
  ElMessage.info(`删除${type}资源功能待实现`)
}

// 初始化
onMounted(() => {
  initData()
})
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 40px 24px;
}

.page-header {
  text-align: center;
  margin-bottom: 32px;
  
  .page-title {
    font-size: 32px;
    font-weight: 700;
    margin: 0;
    color: #202124;
  }
  
  .page-subtitle {
    margin-top: 8px;
    color: #5f6368;
    font-size: 16px;
  }
}

.gemini-tabs {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-bottom: 24px;
  background: #f1f3f4;
  padding: 4px;
  border-radius: 100px;
  width: fit-content;
  margin-left: auto;
  margin-right: auto;

  .tab-item {
    padding: 8px 24px;
    border-radius: 20px;
    font-size: 14px;
    font-weight: 500;
    color: #5f6368;
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

    &.active {
      background: #ffffff;
      color: #1a73e8;
      box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }
    
    &:hover:not(.active) {
      background: rgba(255,255,255,0.5);
    }
  }
}

.gemini-content-card {
  border-radius: 24px;
  border: none;
  background: #ffffff;
  box-shadow: 0 4px 24px rgba(0,0,0,0.03);
  padding: 12px;
}

.card-top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px 24px;
  
  h3 {
    margin: 0;
    font-size: 18px;
    font-weight: 600;
  }
}

.create-btn {
  border-radius: 12px;
  background: linear-gradient(90deg, #4285f4, #1a73e8);
  border: none;
  padding: 10px 20px;
  font-weight: 500;
  
  &:hover {
    opacity: 0.9;
  }
}

.resource-table {
  :deep(th.el-table__cell) {
    background: transparent;
    font-weight: 600;
    color: #5f6368;
  }
  
  :deep(td.el-table__cell) {
    padding: 16px 0;
  }
}

.font-bold { font-weight: 600; color: #3c4043; }
.text-gray { color: #80868b; font-size: 13px; }

.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
  
  &.bg-green { background: #34a853; }
  &.bg-gray { background: #dadce0; }
}

.mr-1 { margin-right: 4px; }
</style>