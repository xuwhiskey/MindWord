<template>
  <div class="paragraph p-12-24">
    <div class="flex align-center mb-16" style="width: 78%">
      <back-button to="-1" style="margin-left: -4px" class="mr-8"></back-button>
      <h3 class="gemini-title" style="display: inline-block">{{ documentDetail?.name }}</h3>
      <el-text type="info" v-if="documentDetail?.type === '1'" class="ml-8">
        （{{ $t('views.document.form.source_url.label') }}：<el-link
          :href="documentDetail?.meta?.source_url"
          target="_blank"
          type="primary"
        >
          <span class="break-all">{{ documentDetail?.meta?.source_url }} </span></el-link
        >）
      </el-text>
    </div>

    <div class="header-button" v-if="!shareDisabled &&  permissionPrecise.doc_edit(id)">
      <template v-if="!isBatch">
        <el-button @click="batchSelectedHandle(true)" round>
          {{ $t('views.paragraph.setting.batchSelected') }}
        </el-button>
        <el-button @click="addParagraph" type="primary" :disabled="loading" round class="gemini-primary-btn">
          <el-icon class="mr-4"><Plus /></el-icon>
          {{ $t('views.paragraph.addParagraph') }}
        </el-button>
      </template>
      <template v-else>
        <el-button @click="batchSelectedHandle(false)" round>
          {{ $t('views.paragraph.setting.cancelSelected') }}
        </el-button>
      </template>
    </div>

    <el-card
      style="--el-card-padding: 0; border: none; overflow: visible;"
      shadow="never"
      class="paragraph__main mt-8"
      v-loading="(paginationConfig.current_page === 1 && loading) || changeStateloading"
    >
      <div class="flex-between p-12-16 border-b-none mb-8">
        <el-input
          v-model="search"
          :placeholder="$t('common.search')"
          class="gemini-search-input"
          style="width: 320px"
          @change="searchHandle"
          clearable
        >
          <template #prefix>
             <el-icon><Search /></el-icon>
          </template>
          <template #prepend>
            <el-select v-model="searchType" placeholder="Select" style="width: 90px" class="gemini-select-prepend">
              <el-option :label="$t('common.title')" value="title" />
              <el-option :label="$t('common.content')" value="content" />
            </el-select>
          </template>
        </el-input>
      </div>

      <div class="w-full">
        <el-empty v-if="paragraphDetail.length == 0" :description="$t('common.noData')" />
        <div v-else>
          <el-scrollbar class="paragraph-scollbar" :style="{ height: 'calc(100vh - 215px)' }">
            <div class="paragraph-detail pb-80">
                <el-checkbox-group v-model="multipleSelection">
                  <InfiniteScroll
                    :size="paragraphDetail.length"
                    :total="paginationConfig.total"
                    :page_size="paginationConfig.page_size"
                    v-model:current_page="paginationConfig.current_page"
                    @load="getParagraphList"
                    :loading="loading"
                  >
                    <VueDraggable
                      ref="el"
                      v-model="paragraphDetail"
                      :disabled="isBatch === true || shareDisabled || dialogVisible || !permissionPrecise.doc_edit(id)"
                      handle=".handle"
                      :animation="200"
                      ghostClass="gemini-ghost"
                      @end="onEnd"
                    >
                      <template v-for="(item, index) in paragraphDetail" :key="item.id">
                        <div :id="`m${item.id}`" class="flex mb-16 align-start transition-all">
                          <div class="paragraph-card flex w-full" v-if="isBatch === true">
                            <el-checkbox :value="item.id" class="mt-24 mr-16" />
                            <ParagraphCard :data="item" class="mb-8 w-full" :disabled="true" @clickCard="toggleSelect(item.id)"/>
                          </div>
                          <div class="handle paragraph-card flex w-full" :id="item.id" v-else>
                            <div class="drag-handle-container mr-8 mt-24 cursor">
                                <img
                                  src="@/assets/icon_g_sort.svg"
                                  alt=""
                                  height="15"
                                  class="handle-img"
                                />
                            </div>

                            <ParagraphCard
                              :data="item"
                              :showMoveUp="index !== 0"
                              :showMoveDown="index < paragraphDetail.length-1"
                              class="mb-8 w-full"
                              @changeState="changeState"
                              @deleteParagraph="deleteParagraph"
                              @move="(val: string)=>onEnd(null, {paragraph_id: item.id,new_position: val==='up'?index-1:index+1}, index)"
                              @refresh="refresh"
                              @refreshMigrateParagraph="refreshMigrateParagraph"
                              :disabled="shareDisabled"
                              @dialogVisibleChange="dialogVisibleChange"
                            />
                          </div>
                        </div>
                      </template>
                    </VueDraggable>
                  </InfiniteScroll>
                </el-checkbox-group>
              </div>
            </el-scrollbar>
          </div>
        </div>
      <transition name="el-fade-in-linear">
        <div class="mul-operation-float shadow-lg" v-if="isBatch === true">
          <div class="flex-center">
            <span class="mr-16 font-bold text-primary">
              {{ multipleSelection.length }} {{ $t('views.document.items') }}
            </span>
            <el-divider direction="vertical" />
            <el-button link :disabled="multipleSelection.length === 0" @click="openSelectDocumentDialog()">
              <AppIcon iconName="app-migrate" class="mr-4"></AppIcon>
              {{ $t('views.document.setting.migration') }}
            </el-button>
            <el-button link type="danger" :disabled="multipleSelection.length === 0" @click="deleteMulParagraph">
              <el-icon class="mr-4"><Delete /></el-icon>
              {{ $t('common.delete') }}
            </el-button>
             <el-divider direction="vertical" />
             <el-button link @click="batchSelectedHandle(false)">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </div>
      </transition>
    </el-card>

    <ParagraphDialog
      ref="ParagraphDialogRef"
      :title="title"
      :apiType="apiType"
      @refresh="refresh"
    />
    <SelectDocumentDialog
      ref="SelectDocumentDialogRef"
      @refresh="refreshMigrateParagraph"
      :apiType="apiType"
    />
  </div>
</template>
<script setup lang="ts">
import { reactive, ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import ParagraphDialog from './component/ParagraphDialog.vue'
import ParagraphCard from './component/ParagraphCard.vue'
import SelectDocumentDialog from './component/SelectDocumentDialog.vue'
import { VueDraggable } from 'vue-draggable-plus'
import { MsgSuccess, MsgConfirm } from '@/utils/message'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'
import permissionMap from '@/permission'
import { t } from '@/locales'
import {cloneDeep} from "lodash";

// ... (Script 逻辑保持不变，为了节省篇幅，此处省略 script 内容，请保留原有逻辑)
// 记得保留原有的 script 内容!
const route = useRoute()
const {
  params: { id, documentId },
  query: { type, isShared },
} = route as any

const apiType = computed(() => {
  return type as 'systemShare' | 'workspace' | 'systemManage'
})
const shareDisabled = computed(() => {
  return isShared === 'true'
})
const permissionPrecise = computed(() => {
  return permissionMap['knowledge'][apiType.value]
})


const SelectDocumentDialogRef = ref()
const ParagraphDialogRef = ref()
const loading = ref(false)
const changeStateloading = ref(false)
const documentDetail = ref<any>({})
const paragraphDetail = ref<any[]>([])
const title = ref('')
const search = ref('')
const searchType = ref('title')

const dialogVisible = ref(false)
watch(()=>ParagraphDialogRef.value?.dialogVisible, (val: boolean) => {
  dialogVisible.value = val
})
function dialogVisibleChange(val: boolean) {
  dialogVisible.value = val
}

// 批量操作
const isBatch = ref(false)
const multipleSelection = ref<any[]>([])

function toggleSelect(id: number) {
  const index = multipleSelection.value.indexOf(id)
  if (index === -1) {
    multipleSelection.value.push(id)
  } else {
    multipleSelection.value.splice(index, 1)
  }
}

const paginationConfig = reactive({
  current_page: 1,
  page_size: 30,
  total: 0,
})

function deleteParagraph(id: string) {
  const index = paragraphDetail.value.findIndex((v) => v.id === id)
  paragraphDetail.value.splice(index, 1)
}

function changeState(id: string) {
  const index = paragraphDetail.value.findIndex((v) => v.id === id)
  paragraphDetail.value[index].is_active = !paragraphDetail.value[index].is_active
}

function refreshMigrateParagraph(data: any) {
  if (data) {
    multipleSelection.value = [data.id]
  }
  paragraphDetail.value = paragraphDetail.value.filter(
    (v) => !multipleSelection.value.includes(v.id),
  )
  multipleSelection.value = []
  MsgSuccess(t('views.document.tip.migrationSuccess'))
}

function openSelectDocumentDialog(row?: any) {
  if (row) {
    multipleSelection.value = [row.id]
  }
  SelectDocumentDialogRef.value.open(multipleSelection.value)
}
function deleteMulParagraph() {
  MsgConfirm(
    `${t('views.document.delete.confirmTitle1')} ${multipleSelection.value.length} ${t('views.document.delete.confirmTitle2')}`,
    t('views.paragraph.delete.confirmMessage'),
    {
      confirmButtonText: t('common.confirm'),
      confirmButtonClass: 'danger',
    },
  )
    .then(() => {
      loadSharedApi({ type: 'paragraph', systemType: apiType.value })
        .putMulParagraph(id, documentId, multipleSelection.value, changeStateloading)
        .then(() => {
          paragraphDetail.value = paragraphDetail.value.filter(
            (v) => !multipleSelection.value.includes(v.id),
          )
          multipleSelection.value = []
          MsgSuccess(t('views.document.delete.successMessage'))
        })
    })
    .catch(() => {})
}

function batchSelectedHandle(bool: boolean) {
  isBatch.value = bool
  multipleSelection.value = []
}

function searchHandle() {
  paginationConfig.current_page = 1
  paragraphDetail.value = []
  getParagraphList()
}

function addParagraph() {
  title.value = t('views.paragraph.addParagraph')
  ParagraphDialogRef.value.open()
}

function getDetail() {
  loadSharedApi({ type: 'document', isShared: shareDisabled.value, systemType: apiType.value })
    .getDocumentDetail(id, documentId, loading)
    .then((res: any) => {
      documentDetail.value = res.data
    })
}

function getParagraphList() {
  loadSharedApi({ type: 'paragraph', isShared: shareDisabled.value, systemType: apiType.value })
    .getParagraphPage(
      id,
      documentId,
      paginationConfig,
      search.value && { [searchType.value]: search.value },
      loading,
    )
    .then((res: any) => {
      paragraphDetail.value = [...paragraphDetail.value, ...res.data.records]
      paginationConfig.total = res.data.total
    })
}

function refresh(data: any) {
  if (data) {
    const index = paragraphDetail.value.findIndex((v) => v.id === data.id)
    paragraphDetail.value.splice(index, 1, data)
  } else {
    paginationConfig.current_page = 1
    paragraphDetail.value = []
    getParagraphList()
  }
}

function onEnd(event?: any, params?: any, index?: number) {
  // console.log('onEnd', event, params, index)
  const p  = cloneDeep(params)
  if (p) {
    p.new_position = p.new_position + 1 // 由于拖拽时会将当前段落位置作为新位置，所以需要加1
  }
  const obj = p ?? {
    paragraph_id: paragraphDetail.value[event.newIndex].id, // 当前拖动的段落ID
    new_position: paragraphDetail.value[event.newIndex + 1].position, // 新位置的段落位置
  }
  loadSharedApi({ type: 'paragraph', systemType: apiType.value }).putAdjustPosition(
    id,
    documentId,
    obj,
    loading,
  )
  if(params) {
    const movedItem = paragraphDetail.value.splice(index as number, 1)[0]
    paragraphDetail.value.splice(params.new_position, 0, movedItem)
  }
}

onMounted(() => {
  getDetail()
  getParagraphList()
})
</script>
<style lang="scss" scoped>
.paragraph {
  position: relative;
  background-color: var(--app-layout-bg-color); /* 确保背景色统一 */
  min-height: 100vh;

  .gemini-title {
    font-size: 20px;
    font-weight: 500;
    color: var(--app-text-color-primary);
  }

  .header-button {
    position: absolute;
    right: 24px;
    top: 20px;
    .gemini-primary-btn {
      border-radius: 20px;
      padding: 8px 20px;
    }
  }

  /* 搜索框 Gemini 风格 */
  :deep(.gemini-search-input) {
    .el-input__wrapper {
      border-radius: 24px;
      box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05), 0 0 0 1px var(--el-border-color) inset;
      padding-left: 16px;
      transition: all 0.3s ease;
      background-color: #f0f4f9; /* 浅灰色背景 */

      &.is-focus {
        background-color: #fff;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1), 0 0 0 1px var(--el-color-primary) inset;
      }
    }
    .el-input-group__prepend {
      background: transparent;
      box-shadow: none;
      padding: 0 10px;
    }
  }

  .paragraph-detail {
    max-width: 900px; /* 稍微缩窄以增加阅读感 */
    margin: 0 auto;
    padding-top: 16px;

    .el-checkbox-group {
      font-size: inherit;
      line-height: inherit;
    }
  }

  &__main {
    position: relative;
    box-sizing: border-box;
    background: transparent;
    
    /* 悬浮操作栏 */
    .mul-operation-float {
      position: fixed;
      bottom: 32px;
      left: 50%;
      transform: translateX(-50%);
      padding: 8px 24px;
      box-sizing: border-box;
      background: #ffffff;
      border-radius: 100px; /* 全圆角 */
      border: 1px solid var(--el-border-color-light);
      z-index: 100;
      display: flex;
      align-items: center;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12); /* 悬浮阴影 */
    }
  }

  .paragraph-card {
    &.handle {
      .drag-handle-container {
         width: 20px;
         display: flex;
         justify-content: center;
         .handle-img {
            visibility: hidden;
            opacity: 0.5;
         }
      }
      
      &:hover {
        .handle-img {
          visibility: visible;
        }
      }
    }
  }
}

/* 拖拽占位符样式 */
.gemini-ghost {
  opacity: 0.5;
  background: var(--el-color-primary-light-9);
  border: 1px dashed var(--el-color-primary);
  border-radius: 16px;
}
</style>