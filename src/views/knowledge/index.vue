<template>
  <div class="knowledge-page-wrapper gemini-theme">
    <LayoutContainer showCollapse class="knowledge-manage">
      
      <template #left>
        <div class="gemini-sidebar">
          <h4 class="sidebar-heading">知识库管理</h4>
          
          <div class="create-section">
            <h5 class="section-sub-title">新建</h5>
            
            <div class="gemini-action-card blue-hover" @click="openCreateDialog('GENERAL')">
              <div class="icon-skin blue-skin">
                <img src="@/assets/knowledge/icon_kb_doc.svg" alt="" />
              </div>
              <div class="action-info">
                <div class="title">通用知识库</div>
                <div class="desc">上传文档构建体系</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>
            
            <div class="gemini-action-card purple-hover" @click="openCreateDialog('WEB')">
              <div class="icon-skin purple-skin">
                <img src="@/assets/knowledge/icon_kb_web.svg" alt="" />
              </div>
              <div class="action-info">
                <div class="title">网页知识库</div>
                <div class="desc">抓取网页链接内容</div>
              </div>
              <el-icon class="arrow"><ArrowRight /></el-icon>
            </div>
          </div>
          
          <div class="stats-section">
            <h5 class="section-sub-title">概览</h5>
            <div class="stats-grid">
              <div class="stat-box">
                <div class="stat-value blue-text">{{ paginationConfig.total || 0 }}</div>
                <div class="stat-label">知识库总数</div>
              </div>
              <div class="stat-box">
                <div class="stat-value green-text">{{ knowledgeList.length || 0 }}</div>
                <div class="stat-label">当前展示</div>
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
                知识库列表
                <span v-if="paginationConfig.total" class="count-badge">{{ paginationConfig.total }}</span>
              </h2>
              <el-tag v-if="currentFilter" type="info" closable class="filter-tag" @close="clearFilter">
                {{ currentFilter }}
              </el-tag>
            </div>
            <div class="header-right">
              <el-tooltip content="刷新列表" placement="bottom">
                <div class="icon-btn" @click="refreshKnowledgeList">
                  <el-icon><Refresh /></el-icon>
                </div>
              </el-tooltip>
            </div>
          </div>
        </template>

        <template #search>
          <div class="gemini-search-bar">
            <div class="search-inputs">
              <el-select
                v-model="search_type"
                class="search-select"
                @change="search_type_change"
                placeholder="搜索类型"
              >
                <template #prefix><el-icon><Search /></el-icon></template>
                <el-option label="名称" value="name" />
                <el-option label="创建者" value="create_user" />
                <el-option label="类型" value="type" />
              </el-select>

              <div class="divider"></div>

              <el-input
                v-if="search_type === 'name'"
                v-model="search_form.name"
                class="search-input-field"
                @change="searchHandle"
                placeholder="搜索知识库名称..."
                clearable
              />
              <el-select
                v-else-if="search_type === 'create_user'"
                v-model="search_form.create_user"
                class="search-input-field"
                @change="searchHandle"
                filterable
                clearable
                placeholder="选择创建者"
              >
                <el-option v-for="u in user_options" :key="u.id" :value="u.id" :label="u.nick_name" />
              </el-select>
              
              <el-select
                v-else-if="search_type === 'type'"
                v-model="search_form.type"
                class="search-input-field"
                @change="searchHandle"
                clearable
                placeholder="选择类型"
              >
                <el-option label="通用知识库" value="0" />
                <el-option label="网页知识库" value="1" />
              </el-select>
            </div>

            <div class="search-actions">
              <div class="icon-btn danger" @click="clearSearch" v-if="hasSearchValue">
                <el-icon><Delete /></el-icon>
              </div>
            </div>
          </div>
        </template>

        <div
          v-loading="paginationConfig.current_page === 1 && loading"
          class="card-grid-container"
        >
          <InfiniteScroll
            :size="knowledgeList.length"
            :total="paginationConfig.total"
            :page_size="paginationConfig.page_size"
            v-model:current_page="paginationConfig.current_page"
            @load="getList"
            :loading="loading"
          >
            <el-row v-if="knowledgeList.length > 0" :gutter="24" class="w-full">
              <template v-for="(item, index) in knowledgeList" :key="index">
                <el-col :xs="24" :sm="12" :md="12" :lg="8" :xl="6" class="mb-24">
                  <div class="gemini-card-wrapper">
                    <CardBox
                      :title="item.name"
                      :description="item.description || item.desc || '暂无描述'"
                      class="gemini-styled-card"
                      @click="goKnowledge(item)"
                    >
                      <template #icon>
                        <div :class="['card-icon-skin', item.type === 1 ? 'purple-skin' : 'blue-skin']">
                          <KnowledgeIcon :type="item.type" />
                        </div>
                      </template>
                      <template #subTitle>
                        <div class="card-meta">
                           <el-avatar :size="20" class="creator-avatar">{{ (item.nick_name || 'U')[0] }}</el-avatar>
                           <span class="creator-name">{{ item.nick_name || '未知用户' }}</span>
                        </div>
                      </template>
                      <template #tag>
                        <div class="status-badge" :class="item.type === 1 ? 'purple' : 'blue'">
                          {{ item.type === 1 ? 'Web' : 'Doc' }}
                        </div>
                      </template>
                      
                      <template #mouseEnter>
                        <div class="action-overlay">
                          <el-dropdown 
                            trigger="click" 
                            @command="handleCommand" 
                            placement="bottom-end"
                            popper-class="gemini-dropdown"
                          >
                            <div class="more-btn" @click.stop>
                              <el-icon><MoreFilled /></el-icon>
                            </div>
                            <template #dropdown>
                              <el-dropdown-menu>
                                <el-dropdown-item :command="{ action: 'edit', item }">
                                  <el-icon><Edit /></el-icon>编辑
                                </el-dropdown-item>
                                <el-dropdown-item :command="{ action: 'delete', item }" divided style="color: #F56C6C;">
                                  <el-icon><Delete /></el-icon>删除
                                </el-dropdown-item>
                              </el-dropdown-menu>
                            </template>
                          </el-dropdown>
                        </div>
                      </template>
                    </CardBox>
                  </div>
                </el-col>
              </template>
            </el-row>
            <el-empty v-else description="暂无知识库" :image-size="200" />
          </InfiniteScroll>
        </div>
      </ContentContainer>
    </LayoutContainer>

    <CreateKnowledgeDialog ref="CreateKnowledgeDialogRef" @refresh="refreshList" />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowRight, MoreFilled, Edit, Delete, Refresh, Search } from '@element-plus/icons-vue'
import LayoutContainer from '@/components/layout-container/index.vue'
import ContentContainer from '@/components/content-container/index.vue'
import CardBox from '@/components/card-box/index.vue'
import KnowledgeIcon from '@/components/knowledge-icon/index.vue'
import InfiniteScroll from '@/components/infinite-scroll/index.vue'
import CreateKnowledgeDialog from '@/views/knowledge/create-component/CreateKnowledgeDialog.vue'
import KnowledgeApi from '@/api/knowledge/knowledge'
import WorkspaceApi from '@/api/workspace/workspace'
import useStore from '@/stores'

const router = useRouter()
const { user } = useStore()

const loading = ref(false)
const search_type = ref('name')
const search_form = ref<any>({ name: '', create_user: '', type: '' })
const user_options = ref<any[]>([])
const paginationConfig = reactive({ current_page: 1, page_size: 30, total: 0 })
const knowledgeList = ref<any[]>([])
const CreateKnowledgeDialogRef = ref()

const hasSearchValue = computed(() => {
  return search_form.value.name || search_form.value.create_user || search_form.value.type
})

const currentFilter = computed(() => {
  if (search_form.value[search_type.value]) {
    const val = search_form.value[search_type.value]
    if (search_type.value === 'type') return val === '0' ? '类型: 通用' : '类型: 网页'
    if (search_type.value === 'create_user') {
      const u = user_options.value.find(x => x.id === val)
      return `创建者: ${u ? u.nick_name : val}`
    }
    return `名称: ${val}`
  }
  return null
})

// 方法定义
const openCreateDialog = (type: string) => CreateKnowledgeDialogRef.value.open('default', type)

const getList = () => {
  const params: any = { folder_id: 'default' }
  if (search_form.value[search_type.value]) params[search_type.value] = search_form.value[search_type.value]
  
  KnowledgeApi.getKnowledgeListPage(paginationConfig, params, loading).then((res) => {
    paginationConfig.total = res.data.total
    if (paginationConfig.current_page === 1) {
      knowledgeList.value = res.data.records || []
    } else {
      knowledgeList.value = [...knowledgeList.value, ...(res.data.records || [])]
    }
  }).catch(err => console.error(err))
}

const refreshList = () => {
  knowledgeList.value = []
  paginationConfig.current_page = 1
  getList()
}

const searchHandle = () => {
  paginationConfig.current_page = 1
  knowledgeList.value = []
  getList()
}

const search_type_change = () => {
  search_form.value = { name: '', create_user: '', type: '' }
}

const clearSearch = () => {
  search_form.value = { name: '', create_user: '', type: '' }
  searchHandle()
}

const clearFilter = () => clearSearch()

const refreshKnowledgeList = () => refreshList()

const goKnowledge = (item: any) => {
  router.push({ path: `/knowledge/${item.id}/default/document` })
}

const handleCommand = (command: any) => {
  const { action, item } = command
  if (action === 'edit') {
    router.push({ path: `/knowledge/${item.id}/default/setting` })
  } else if (action === 'delete') {
    ElMessageBox.confirm(
      `确定要删除知识库"${item.name}"吗？这将不可恢复。`,
      '删除确认',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning', confirmButtonClass: 'el-button--danger' }
    ).then(async () => {
      loading.value = true
      try {
        const res = await KnowledgeApi.delKnowledge(item.id, loading)
        if (res?.code === 200) {
          ElMessage.success('删除成功')
          refreshList()
        }
      } finally {
        loading.value = false
      }
    })
  }
}

onMounted(() => {
  getList()
  WorkspaceApi.getAllMemberList(user.getWorkspaceId(), loading).then((res) => {
    user_options.value = res.data
  })
})
</script>

<style lang="scss" scoped>
// 变量定义 - 保持与 Dashboard 一致
$bg-color: #F8F9FA;
$card-bg: #FFFFFF;
$text-main: #1F2329;
$text-sub: #646A73;
$primary-blue: #3370FF;
$radius-lg: 24px;
$radius-md: 16px;
$shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.03);
$shadow-hover: 0 12px 32px rgba(0, 0, 0, 0.08);

.knowledge-page-wrapper {
  height: 100%;
  width: 100%;
  background-color: $bg-color;
  font-family: 'Inter', -apple-system, sans-serif;
}

// 侧边栏样式
.gemini-sidebar {
  padding: 24px 20px;
  height: 100%;
  box-sizing: border-box;
  background: #FFFFFF;
  border-right: 1px solid rgba(0,0,0,0.04);

  .sidebar-heading {
    font-size: 20px;
    font-weight: 700;
    color: $text-main;
    margin: 0 0 32px 0;
    letter-spacing: -0.5px;
  }

  .section-sub-title {
    font-size: 12px;
    font-weight: 600;
    color: #8F959E;
    margin-bottom: 16px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  // 动作卡片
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
      
      img { width: 20px; height: 20px; }
      
      &.blue-skin { background: #3370ff; }
      &.purple-skin { background: #7f3bf5; }
    }

    .action-info {
      flex: 1;
      .title { font-size: 14px; font-weight: 600; color: $text-main; margin-bottom: 2px; }
      .desc { font-size: 12px; color: $text-sub; }
    }

    .arrow { opacity: 0; transform: translateX(-5px); transition: all 0.3s; color: $text-sub; }

    &:hover {
      background: #FFFFFF;
      box-shadow: $shadow-sm;
      .arrow { opacity: 1; transform: translateX(0); }
      
      &.blue-hover { border-color: rgba(51, 112, 255, 0.2); }
      &.purple-hover { border-color: rgba(156, 39, 176, 0.2); }
    }
  }

  // 统计网格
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
        &.blue-text { color: $primary-blue; }
        &.green-text { color: #4CAF50; }
      }
      .stat-label { font-size: 12px; color: $text-sub; }
    }
  }
}

// 主内容区样式
.gemini-content {
  padding: 0 32px 32px 32px;
  background-color: $bg-color;

  .gemini-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 32px 0 24px 0;
    
    .header-left {
      display: flex;
      align-items: center;
      gap: 16px;
      
      .page-title {
        font-size: 24px;
        font-weight: 700;
        color: $text-main;
        margin: 0;
        display: flex;
        align-items: center;
        
        .count-badge {
          background: #E0EAFF;
          color: $primary-blue;
          font-size: 12px;
          padding: 2px 8px;
          border-radius: 10px;
          margin-left: 8px;
          vertical-align: middle;
        }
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
      color: $text-main;
      transition: all 0.3s;
      
      &:hover { transform: translateY(-2px); color: $primary-blue; }
      &.danger:hover { color: #F56C6C; background: #FEF0F0; }
    }
  }

  // 搜索栏
  .gemini-search-bar {
    background: #FFFFFF;
    border-radius: 100px;
    padding: 6px 6px 6px 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    box-shadow: $shadow-sm;
    margin-bottom: 32px;
    max-width: 800px;
    border: 1px solid rgba(0,0,0,0.02);

    .search-inputs {
      display: flex;
      align-items: center;
      flex: 1;

      .search-select {
        width: 130px;
        :deep(.el-input__wrapper) { box-shadow: none !important; padding-left: 0; background: transparent; }
        :deep(.el-input__inner) { font-weight: 600; color: $text-main; }
      }

      .divider { width: 1px; height: 20px; background: #EDEEF0; margin: 0 12px; }

      .search-input-field {
        flex: 1;
        :deep(.el-input__wrapper) { box-shadow: none !important; background: transparent; }
        :deep(.el-input__inner) { font-size: 15px; }
      }
    }
    
    .search-actions { display: flex; gap: 8px; }
  }
}

// 卡片深度定制
.gemini-card-wrapper {
  height: 100%;
  
  :deep(.card-box) {
    border: 1px solid rgba(0,0,0,0.02);
    border-radius: $radius-lg;
    background: #FFFFFF;
    box-shadow: $shadow-sm;
    transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1);
    height: 200px; // 固定高度，更整齐
    overflow: visible; // 允许菜单溢出
    
    &:hover {
      transform: translateY(-8px);
      box-shadow: $shadow-hover;
    }

    // 图标区域
    .card-icon-skin {
      width: 48px;
      height: 48px;
      border-radius: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 24px;
      margin-bottom: 16px;
      
      &.blue-skin { background: #3370ff; color: #fff; }
      &.purple-skin { background: #7f3bf5; color: #fff; }
    }

    // 标题区域
    .title { font-size: 18px; font-weight: 700; color: $text-main; margin-bottom: 8px; }
    .description { font-size: 14px; color: $text-sub; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }

    // 副标题/作者
    .card-meta {
      display: flex;
      align-items: center;
      margin-top: auto;
      
      .creator-avatar { background: #E0EAFF; color: $primary-blue; font-size: 10px; font-weight: 700; margin-right: 8px; }
      .creator-name { font-size: 13px; color: #8F959E; font-weight: 500; }
    }

    // 标签
    .status-badge {
      font-size: 12px;
      font-weight: 600;
      padding: 4px 10px;
      border-radius: 100px;
      
      &.blue { background: #E0EAFF; color: #3370FF; }
      &.purple { background: #F3E5F5; color: #9C27B0; }
    }

    // 更多操作按钮
    .action-overlay {
      position: absolute;
      top: 20px;
      right: 20px;
      z-index: 10;
      
      .more-btn {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        background: #F2F3F5;
        display: flex;
        align-items: center;
        justify-content: center;
        color: $text-main;
        cursor: pointer;
        transition: all 0.2s;
        
        &:hover { background: #E4E6E8; }
      }
    }
  }
}

// 响应式调整
@media (max-width: 768px) {
  .gemini-content { padding: 16px; }
  .gemini-search-bar { flex-direction: column; border-radius: 16px; padding: 12px; gap: 12px; .search-inputs { width: 100%; } }
}
</style>

<style>
/* 全局覆盖 Element Plus 下拉菜单样式，使其匹配 Gemini 风格 */
.gemini-dropdown {
  border-radius: 12px !important;
  border: none !important;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.12) !important;
  padding: 6px !important;
}
.gemini-dropdown .el-dropdown-menu__item {
  border-radius: 8px;
  margin: 2px 0;
  padding: 8px 16px;
  font-weight: 500;
}
.gemini-dropdown .el-dropdown-menu__item:hover {
  background-color: #F5F6F7;
  color: #3370FF;
}
</style>