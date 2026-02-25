<template>
  <el-dialog
    :title="$t('views.application.dialog.addKnowledge')"
    v-model="dialogVisible"
    width="1000"
    append-to-body
    class="gemini-dialog addKnowledge-dialog"
    align-center
    :close-on-click-modal="false"
    :close-on-press-escape="false"
  >
    <template #header>
      <div class="dialog-header-row">
        <div class="left-section">
          <h4 class="dialog-title">
            {{ $t('views.application.dialog.addKnowledge') }}
          </h4>
          <span class="sub-title">
            {{ $t('views.application.dialog.addKnowledgePlaceholder') }}
          </span>
        </div>
        <el-button link class="refresh-btn" @click="refresh">
          <el-icon :size="18"><Refresh /></el-icon>
        </el-button>
      </div>
    </template>

    <div class="knowledge-selection-container">
      <div class="search-section">
        <el-input
          v-model="searchValue"
          :placeholder="$t('common.search')"
          prefix-icon="Search"
          class="custom-search-input"
          clearable
          @input="filterKnowledge"
        />
        <div class="selected-count" v-if="checkList.length > 0">
          已选择 <span class="purple-text">{{ checkList.length }}</span> 个知识库
        </div>
      </div>

      <div class="scroll-container">
        <el-scrollbar>
          <div class="knowledge-list-content">
            <div v-if="loading" class="loading-wrapper">
               <el-skeleton :rows="3" animated />
            </div>
            <el-row :gutter="16" v-else-if="filteredKnowledgeList.length">
              <el-col
                :span="12"
                v-for="(item, index) in filteredKnowledgeList"
                :key="index"
                class="mb-12"
              >
                <CardCheckbox
                  value-field="id"
                  :data="item"
                  v-model="checkList"
                  @change="changeHandle"
                  class="custom-checkbox-card"
                >
                  <div class="knowledge-item-card">
                    <div class="icon-box">
                       <KnowledgeIcon :type="item.type" />
                    </div>
                    <div class="info-box">
                      <div class="name" :title="item.name">{{ item.name }}</div>
                      <div class="tags">
                         <el-tag v-if="item.type === 1" type="warning" size="small" effect="plain" round>网页</el-tag>
                         <el-tag v-else type="primary" size="small" effect="plain" round>通用</el-tag>
                      </div>
                    </div>
                  </div>
                </CardCheckbox>
              </el-col>
            </el-row>
            <el-empty :description="$t('common.noData')" :image-size="120" v-else />
          </div>
        </el-scrollbar>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer-content">
        <div class="footer-left">
          <template v-if="checkList.length > 0">
             <span class="selected-text">{{ $t('common.selected') }} <b>{{ checkList.length }}</b></span>
             <el-button link type="primary" @click="clearCheck" class="clear-btn">
               {{ $t('common.clear') }}
             </el-button>
          </template>
        </div>
        <div class="footer-right">
          <el-button @click.prevent="dialogVisible = false" class="cancel-btn">
            {{ $t('common.cancel') }}
          </el-button>
          <el-button type="primary" @click="submitHandle" class="confirm-btn">
            {{ $t('common.add') }}
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import useStore from '@/stores'
import KnowledgeApi from '@/api/knowledge/knowledge'
import { Refresh, Search } from '@element-plus/icons-vue' // 确保导入图标

const props = defineProps({
  data: {
    type: Array<any>,
    default: () => [],
  },
  loading: Boolean,
})

const emit = defineEmits(['addData'])
const { user } = useStore()

const dialogVisible = ref<boolean>(false)
const checkList = ref<Array<string>>([])
const searchValue = ref('')
const knowledgeList = ref<Array<any>>([])
const loading = ref(false)

const filteredKnowledgeList = computed(() => {
  if (!searchValue.value) {
    return knowledgeList.value
  }
  return knowledgeList.value.filter((v) => 
    v.name.toLowerCase().includes(searchValue.value.toLowerCase())
  )
})

watch(dialogVisible, (bool) => {
  if (!bool) {
    checkList.value = []
    searchValue.value = ''
    knowledgeList.value = []
  }
})

function filterKnowledge() {
  // 搜索功能通过 computed 属性自动处理
}

function getKnowledgeList() {
  const params = { folder_id: 'default' }
  const pagination = {
    current_page: 1,
    page_size: 100,
    total: 0
  }
  
  loading.value = true
  KnowledgeApi.getKnowledgeListPage(pagination, params, loading).then((res: any) => {
    if (res && res.data && res.data.records) {
      knowledgeList.value = res.data.records
    } else {
      knowledgeList.value = []
    }
  }).catch((error: any) => {
    console.error('❌ 获取知识库列表失败:', error)
    knowledgeList.value = []
  }).finally(() => {
    loading.value = false
  })
}

function changeHandle() {
  // console.log('🔍 知识库选择变化:', checkList.value)
}

function clearCheck() {
  checkList.value = []
}

const open = (checked: any) => {
  checkList.value = checked || []
  getKnowledgeList()
  dialogVisible.value = true
}

const submitHandle = () => {
  emit(
    'addData',
    knowledgeList.value.filter((item: any) => checkList.value.includes(item.id)),
  )
  dialogVisible.value = false
}

const refresh = () => {
  searchValue.value = ''
  knowledgeList.value = []
  getKnowledgeList()
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
$primary-purple: #9C27B0;
$text-main: #1F2329;
$text-sub: #646A73;
$border-color: #EBEEF5;

.gemini-dialog {
  :deep(.el-dialog__header) {
    padding: 0;
    margin: 0;
    border-bottom: 1px solid $border-color;
  }
  :deep(.el-dialog__body) {
    padding: 0 !important;
  }
  :deep(.el-dialog__footer) {
    padding: 0;
    margin: 0;
    border-top: 1px solid $border-color;
  }
}

.dialog-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;

  .left-section {
    display: flex;
    align-items: baseline;
    gap: 12px;
    
    .dialog-title {
      font-size: 18px;
      font-weight: 600;
      color: $text-main;
      margin: 0;
    }
    .sub-title {
      font-size: 13px;
      color: $text-sub;
    }
  }

  .refresh-btn {
    color: $text-sub;
    &:hover { color: $primary-purple; }
  }
}

.knowledge-selection-container {
  .search-section {
    padding: 16px 24px;
    border-bottom: 1px solid $border-color;
    background: #FAFAFA;
    display: flex;
    align-items: center;
    justify-content: space-between;

    .custom-search-input {
      width: 280px;
      :deep(.el-input__wrapper) {
        border-radius: 20px;
        box-shadow: 0 0 0 1px #DCDFE6 inset;
        &:hover, &.is-focus {
          box-shadow: 0 0 0 1px $primary-purple inset;
        }
      }
    }

    .selected-count {
      font-size: 13px;
      color: $text-sub;
      .purple-text { color: $primary-purple; font-weight: 600; }
    }
  }

  .scroll-container {
    height: 550px; // 固定高度
    background: #FFF;

    .knowledge-list-content {
      padding: 20px 24px;
      
      .loading-wrapper { padding: 20px; }

      .custom-checkbox-card {
        // 假设 CardCheckbox 内部是一个 display: block 的容器
        width: 100%;
        
        // 选中状态样式需要在 CardCheckbox 组件内部处理，或者通过 :deep 定位 active 类
        // 这里主要定义内部卡片样式
        .knowledge-item-card {
           display: flex;
           align-items: center;
           padding: 12px;
           border-radius: 12px;
           background: #FFF;
           border: 1px solid $border-color;
           transition: all 0.3s;
           
           .icon-box {
             margin-right: 12px;
             font-size: 20px;
             display: flex;
             align-items: center;
           }
           
           .info-box {
             flex: 1;
             min-width: 0;
             .name {
               font-size: 14px;
               font-weight: 500;
               color: $text-main;
               white-space: nowrap;
               overflow: hidden;
               text-overflow: ellipsis;
               margin-bottom: 4px;
             }
           }
        }
        
        // 配合 CardCheckbox 的选中状态样式 (假设 CardCheckbox 渲染为 label.is-checked)
        &.is-checked .knowledge-item-card {
           border-color: $primary-purple;
           background: #F3E5F5;
        }
      }
    }
  }
}

.dialog-footer-content {
  padding: 16px 24px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #FAFAFA;

  .footer-left {
    .selected-text { font-size: 13px; color: $text-main; margin-right: 12px; }
    .clear-btn { font-size: 13px; }
  }

  .footer-right {
    .cancel-btn { border-radius: 8px; }
    .confirm-btn { border-radius: 8px; background: $primary-purple; border-color: $primary-purple; }
  }
}
</style>