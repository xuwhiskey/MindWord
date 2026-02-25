<template>
  <div
    class="paragraph-box transition-all"
    :class="[data.is_active ? '' : 'disabled', { 'is-hover': show }]"
    @mouseenter="cardEnter()"
    @mouseleave="cardLeave()"
    @click.stop="handleClickCard(data)"
    v-loading="loading"
  >
    <div v-show="show && !disabled" class="paragraph-actions" @click.stop>
      <div class="action-bubble shadow-sm">
        <el-switch
          v-if="permissionPrecise.doc_edit(id)"
          :loading="changeStateloading"
          v-model="data.is_active"
          :before-change="() => changeState(data)"
          size="small"
          style="margin-right: 8px"
        />
        
        <el-tooltip :content="$t('common.edit')" placement="top" :show-after="500">
           <el-button link circle @click.stop="editParagraph(data)" v-if="permissionPrecise.doc_edit(id)">
            <el-icon :size="16"><EditPen /></el-icon>
          </el-button>
        </el-tooltip>

        <el-tooltip :content="$t('common.add')" placement="top" :show-after="500">
          <el-button link circle @click.stop="addParagraph(data)" v-if="permissionPrecise.doc_edit(id)">
            <el-icon :size="18"><CirclePlus /></el-icon>
          </el-button>
        </el-tooltip>

        <el-dropdown trigger="click" :teleported="true" v-if="MoreFieldPermission(id)">
          <el-button link circle class="ml-4">
            <el-icon :size="16"><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu class="gemini-dropdown">
              <el-dropdown-item @click.stop="openSelectDocumentDialog(data)"
                v-if="permissionPrecise.doc_edit(id)"
              >
                <AppIcon iconName="app-migrate"></AppIcon>
                {{ $t('views.document.setting.migration') }}</el-dropdown-item
              >
               <el-dropdown-item v-if="permissionPrecise.doc_edit(id)">
                <el-dropdown class="w-full" trigger="hover" :show-arrow="false" placement="right-start" popper-class="move-position-popper">
                  <div class="w-full flex-between" style="line-height: 22px;">
                    <div class="flex align-center">
                      <AppIcon iconName="app-migrate"></AppIcon>
                      {{ $t('views.document.movePosition.title') }}
                    </div>
                    <el-icon class="color-input-placeholder" :size="16" style="margin-right: 0;"><ArrowRight /></el-icon>
                  </div>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item
                        v-if="props.showMoveUp"
                        @click.stop="emit('move', 'up')"
                      >
                        {{ $t('views.document.movePosition.moveUp') }}
                      </el-dropdown-item>
                      <el-dropdown-item
                        v-if="props.showMoveDown"
                        @click.stop="emit('move', 'down')"
                      >
                        {{ $t('views.document.movePosition.moveDown') }}
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </el-dropdown-item>

              <el-dropdown-item icon="Delete" class="text-danger" @click.stop="deleteParagraph(data)" v-if="permissionPrecise.doc_edit(id)">
                {{ $t('common.delete') }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <div class="p-24">
      <MdPreview
        ref="editorRef"
        editorId="preview-only"
        :modelValue="data.content"
        class="md gemini-md"
        style="background: none"
        @clickPreview="handleClickCard(data)"
      />
    </div>

    <ParagraphDialog ref="ParagraphDialogRef" :title="title" @refresh="refresh" :apiType="apiType" />
    <SelectDocumentDialog ref="SelectDocumentDialogRef" @refresh="refreshMigrateParagraph" :apiType="apiType" />
  </div>
</template>

<script setup lang="ts">
// ... script 逻辑保持完全不变
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import ParagraphDialog from '@/views/paragraph/component/ParagraphDialog.vue'
import SelectDocumentDialog from '@/views/paragraph/component/SelectDocumentDialog.vue'
import { MsgSuccess, MsgConfirm } from '@/utils/message'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'
import permissionMap from '@/permission'
import { t } from '@/locales'
const props = defineProps<{
  data: any
  disabled?: boolean
  showMoveUp?: boolean
  showMoveDown?: boolean
}>()


const route = useRoute()
const {
  params: { id, documentId },
  query: { type },
} = route as any

const apiType = computed(() => {
  return type as 'systemShare' | 'workspace' | 'systemManage'
})

const permissionPrecise = computed (() => {
  return permissionMap['knowledge'][apiType.value]
})

const MoreFieldPermission = (id:any) => {
  return permissionPrecise.value.doc_edit(id)
}

const emit = defineEmits(['dialogVisibleChange','clickCard','changeState', 'deleteParagraph', 'refresh', 'refreshMigrateParagraph','move'])
const loading = ref(false)
const changeStateloading = ref(false)
const show = ref(false)
// card上面存在dropdown菜单
const subHovered = ref(false)
function cardEnter() {
  show.value = true
  subHovered.value = false
}

function cardLeave() {
  show.value = subHovered.value
}

async function changeState(row: any) {
  const obj = {
    is_active: !row.is_active,
  }
  await loadSharedApi({ type: 'paragraph', systemType: apiType.value })
    .putParagraph(id, documentId, row.id, obj, changeStateloading)
    .then(() => {
      emit('changeState', row.id)
      return true
    })
    .catch(() => {
      return false
    })
}

function deleteParagraph(row: any) {
  MsgConfirm(
    `${t('views.paragraph.delete.confirmTitle')}?`,
    t('views.paragraph.delete.confirmMessage'),
    {
      confirmButtonText: t('common.confirm'),
      confirmButtonClass: 'danger',
    },
  )
    .then(() => {
      loadSharedApi({ type: 'paragraph', systemType: apiType.value })
        .delParagraph(id, documentId, row.id, loading)
        .then(() => {
          emit('deleteParagraph', row.id)
          MsgSuccess(t('common.deleteSuccess'))
        })
    })
    .catch(() => {})
}

const ParagraphDialogRef = ref()
const title = ref('')
function editParagraph(row: any) {
  if (!props.disabled) {
    title.value = t('views.paragraph.paragraphDetail')
    ParagraphDialogRef.value.open(row)
  }
}

const cardClick = permissionPrecise.value.doc_edit(id)

function handleClickCard(row: any) {
  if (!cardClick || dialogVisible.value)
  {return }
  if (!props.disabled) {
    editParagraph(row)
  }else {
    emit('clickCard')
  }
}

function addParagraph(row: any) {
  title.value = t('views.paragraph.addParagraph')
  ParagraphDialogRef.value.open(row, 'add')
}

const SelectDocumentDialogRef = ref()
function openSelectDocumentDialog(row?: any) {
  SelectDocumentDialogRef.value.open([row.id])
}

function refresh(data?: any) {
  emit('refresh', data)
}

function refreshMigrateParagraph() {
  emit('refreshMigrateParagraph', props.data)
}

const dialogVisible = computed(()=> ParagraphDialogRef.value?.dialogVisible || SelectDocumentDialogRef.value?.dialogVisible)
watch(dialogVisible, (val: boolean)=>{
  emit('dialogVisibleChange', val)
})
</script>

<style lang="scss" scoped>
.paragraph-box {
  background: #fff;
  border-radius: 16px; /* 更大的圆角 */
  position: relative;
  overflow: visible; /* 允许阴影溢出 */
  border: 1px solid transparent; /* 预留边框位置避免抖动 */
  
  /* 默认状态：轻微描边或极浅阴影 */
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);

  &.is-hover {
    background: #fff;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12); /* 悬浮时的 Elevation 效果 */
    transform: translateY(-1px); /* 轻微上浮 */
  }

  &.disabled {
    opacity: 0.7;
    background: #f8f9fa;
    box-shadow: none;
    border: 1px solid var(--el-border-color-lighter);
  }

  .paragraph-actions {
    position: absolute;
    right: 12px;
    top: 12px;
    z-index: 20;

    .action-bubble {
      background: rgba(255, 255, 255, 0.9);
      backdrop-filter: blur(4px);
      padding: 4px 8px;
      border-radius: 24px;
      border: 1px solid var(--el-border-color-lighter);
      display: flex;
      align-items: center;
    }
  }
}
</style>