<template>
  <div class="gemini-container">
    <div class="page-header">
      <h2 class="page-title">操作日志</h2>
      <p class="page-subtitle">监控全系统用户行为轨迹</p>
    </div>
    
    <div class="main-content">
      <div class="filter-island">
        <el-form :model="filterForm" class="filter-flex">
          <div class="filter-group">
            <el-input 
              v-model="filterForm.user" 
              placeholder="搜索用户..." 
              prefix-icon="Search"
              class="gemini-input"
            />
            <el-select 
              v-model="filterForm.operation_type" 
              placeholder="操作类型" 
              clearable
              class="gemini-select"
            >
              <el-option label="登录" value="login" />
              <el-option label="创建" value="create" />
              <el-option label="编辑" value="edit" />
              <el-option label="删除" value="delete" />
              <el-option label="导出" value="export" />
              <el-option label="导入" value="import" />
              <el-option label="查询" value="query" />
            </el-select>
            <el-date-picker
              v-model="filterForm.date_range"
              type="datetimerange"
              range-separator="-"
              start-placeholder="开始时间"
              end-placeholder="结束时间"
              format="YYYY-MM-DD HH:mm"
              class="gemini-date"
            />
          </div>
          <div class="action-group">
            <el-button type="primary" circle @click="searchLogs">
              <el-icon><Search /></el-icon>
            </el-button>
            <el-button circle @click="resetFilters">
              <el-icon><Refresh /></el-icon>
            </el-button>
            <el-divider direction="vertical" />
            <el-button text bg @click="exportLogs">
               <el-icon class="mr-1"><Download /></el-icon> 导出
            </el-button>
          </div>
        </el-form>
      </div>

      <el-card class="gemini-table-card" shadow="never">
        <el-table 
          :data="logList" 
          style="width: 100%" 
          v-loading="loading"
          :header-cell-style="{ background: 'transparent', color: '#5f6368', fontWeight: '600' }"
          class="gemini-table"
        >
          <el-table-column prop="timestamp" label="时间" width="180">
            <template #default="scope">
              <span class="mono-text text-secondary">{{ scope.row.timestamp }}</span>
            </template>
          </el-table-column>
          
          <el-table-column prop="user_name" label="用户" width="140">
            <template #default="scope">
              <div class="user-cell">
                <el-avatar :size="24" class="mr-2" style="background: #e8f0fe; color: #1a73e8">{{ scope.row.user_name?.charAt(0).toUpperCase() }}</el-avatar>
                <span class="font-medium">{{ scope.row.user_name }}</span>
              </div>
            </template>
          </el-table-column>
          
          <el-table-column prop="operation" label="操作行为" min-width="150">
            <template #default="scope">
              <span class="operation-pill">{{ scope.row.operation }}</span>
            </template>
          </el-table-column>
          
          <el-table-column prop="ip" label="IP 源" width="140">
            <template #default="scope">
              <span class="mono-text text-xs">{{ scope.row.ip }}</span>
            </template>
          </el-table-column>
          
          <el-table-column prop="status" label="状态" width="100" align="center">
            <template #default="scope">
              <el-tag 
                :type="scope.row.status === 'success' ? 'success' : 'danger'"
                size="small"
                effect="light"
                round
              >
                {{ scope.row.status === 'success' ? '成功' : '失败' }}
              </el-tag>
            </template>
          </el-table-column>

          <el-table-column label="详情" width="100" align="right" fixed="right">
            <template #default="scope">
              <el-button link type="primary" size="small" @click="viewLogDetail(scope.row)">查看</el-button>
            </template>
          </el-table-column>
        </el-table>
        
        <div class="pagination-container">
          <span class="total-text">共 {{ total }} 条记录</span>
          <el-pagination
            v-model:current-page="currentPage"
            v-model:page-size="pageSize"
            :page-sizes="[10, 20, 50, 100]"
            :total="total"
            layout="prev, pager, next"
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
            background
          />
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
// ... (Script 保持完全不变) ...
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Download, Delete, Search, Refresh } from '@element-plus/icons-vue'
import axios from 'axios'

const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)

const filterForm = reactive({
  user: '',
  operation_type: '',
  date_range: []
})

const logList = ref([])

// 获取操作日志列表
const getOperateLogList = async () => {
  loading.value = true
  try {
    const response = await axios.get(`/admin/api/system/operate_log/${currentPage.value}/${pageSize.value}`)
    logList.value = response.data.data.records
    total.value = response.data.data.total
  } catch (error) {
    console.error('获取操作日志失败:', error)
    ElMessage.error('获取操作日志失败')
  } finally {
    loading.value = false
  }
}

const searchLogs = () => {
  console.log('搜索日志:', filterForm)
  ElMessage.info('搜索日志功能待实现')
}

const resetFilters = () => {
  filterForm.user = ''
  filterForm.operation_type = ''
  filterForm.date_range = []
}

const exportLogs = () => {
  console.log('导出日志')
  ElMessage.info('导出日志功能待实现')
}

const clearLogs = () => {
  console.log('清空日志')
  ElMessage.info('清空日志功能待实现')
}

const viewLogDetail = (log: any) => {
  console.log('查看日志详情:', log)
  ElMessage.info('查看日志详情功能待实现')
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  getOperateLogList()
}

const handleCurrentChange = (page: number) => {
  currentPage.value = page
  getOperateLogList()
}

// 初始化
onMounted(() => {
  getOperateLogList()
})
</script>

<style lang="scss" scoped>
.gemini-container {
  max-width: 1300px;
  margin: 0 auto;
  padding: 32px;
  color: #3c4043;
}

.page-header {
  text-align: center;
  margin-bottom: 32px;
  
  .page-title {
    font-size: 32px;
    font-weight: 700;
    margin: 0;
    background: linear-gradient(90deg, #4285f4, #9b72cb);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  
  .page-subtitle {
    margin-top: 8px;
    color: #80868b;
    font-size: 14px;
  }
}

.filter-island {
  background: #ffffff;
  padding: 12px 24px;
  border-radius: 100px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
  margin-bottom: 24px;
  display: flex;
  align-items: center;
  
  .filter-flex {
    display: flex;
    justify-content: space-between;
    width: 100%;
    align-items: center;
  }

  .filter-group {
    display: flex;
    gap: 12px;
    align-items: center;
  }
  
  .action-group {
    display: flex;
    gap: 8px;
    align-items: center;
  }
}

.gemini-input {
  width: 180px;
  :deep(.el-input__wrapper) {
    box-shadow: none;
    background: #f1f3f4;
    border-radius: 20px;
  }
}

.gemini-select {
  width: 140px;
  :deep(.el-input__wrapper) {
    box-shadow: none;
    background: #f1f3f4;
    border-radius: 20px;
  }
}

.gemini-date {
  width: 260px;
  :deep(.el-input__wrapper) {
    box-shadow: none;
    background: #f1f3f4;
    border-radius: 20px;
  }
}

.gemini-table-card {
  border: none;
  border-radius: 16px;
  background: #fff;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.03);
  padding: 8px;
}

.gemini-table {
  :deep(td.el-table__cell), :deep(th.el-table__cell) {
    border-bottom: 1px solid #f1f3f4;
  }
  :deep(.el-table__inner-wrapper::before) {
    display: none;
  }
}

.mono-text {
  font-family: 'Roboto Mono', monospace;
  letter-spacing: -0.5px;
}

.text-secondary { color: #5f6368; }
.text-xs { font-size: 12px; color: #80868b; }
.font-medium { font-weight: 500; color: #202124; }

.user-cell {
  display: flex;
  align-items: center;
}

.operation-pill {
  display: inline-block;
  background: #f8f9fa;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 13px;
  color: #3c4043;
}

.pagination-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  
  .total-text {
    font-size: 13px;
    color: #80868b;
  }
}

.mr-1 { margin-right: 4px; }
.mr-2 { margin-right: 8px; }
</style>