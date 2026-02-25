<template>
  <LayoutContainer showCollapse class="application-manage">
    <template #left>
      <div class="application-sidebar">
        <h4 class="sidebar-title">{{ $t('views.application.title') }}</h4>

        <div class="create-section">
          <h5 class="section-label">{{ $t('views.application.create.title') }}</h5>

          <div class="create-card simple-card" @click="openCreateDialog('SIMPLE')">
            <div class="card-glow"></div>
            <div class="create-icon-wrapper blue-gradient">
              <img src="@/assets/application/icon_app_simple.svg" alt="" />
            </div>
            <div class="create-info">
              <div class="create-title">{{ $t('views.application.simple') }}</div>
              <div class="create-desc">{{ $t('views.application.simplePlaceholder') }}</div>
            </div>
          </div>

          <div class="create-card workflow-card" @click="openCreateDialog('WORK_FLOW')">
            <div class="card-glow"></div>
            <div class="create-icon-wrapper purple-gradient">
              <img src="@/assets/application/icon_app_workflow.svg" alt="" />
            </div>
            <div class="create-info">
              <div class="create-title">{{ $t('views.application.workflow') }}</div>
              <div class="create-desc">{{ $t('views.application.workflowPlaceholder') }}</div>
            </div>
          </div>

          <div class="create-card import-card" @click="openImportDialog">
            <div class="create-icon-wrapper green-gradient">
              <el-icon><Upload /></el-icon>
            </div>
            <div class="create-info">
              <div class="create-title">{{ $t('views.application.import') }}</div>
              <div class="create-desc">{{ $t('views.application.importPlaceholder') }}</div>
            </div>
          </div>
        </div>

        <el-divider class="sidebar-divider" />

        <div class="stats-section">
          <h5 class="section-label">{{ $t('views.application.stats.title') }}</h5>
          <div class="stats-grid">
            <div class="stats-box">
              <div class="stats-num">{{ applicationStats.total || 0 }}</div>
              <div class="stats-name">{{ $t('views.application.stats.total') }}</div>
            </div>
            <div class="stats-box success">
              <div class="stats-num">{{ applicationStats.published || 0 }}</div>
              <div class="stats-name">{{ $t('views.application.stats.published') }}</div>
            </div>
            <div class="stats-box warning">
              <div class="stats-num">{{ applicationStats.draft || 0 }}</div>
              <div class="stats-name">{{ $t('views.application.stats.draft') }}</div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <ContentContainer class="main-container">
      <template #header>
        <div class="application-header">
          <div class="header-left">
            <h3 class="page-title">{{ $t('views.application.list.title') }}</h3>
            <transition name="el-fade-in">
              <el-tag v-if="currentFilter" type="info" effect="light" round closable @close="clearFilter" class="filter-tag">
                {{ currentFilter }}
              </el-tag>
            </transition>
          </div>
          <div class="header-right">
            <el-button class="icon-btn" @click="refreshApplicationList" :icon="Refresh" circle plain />
          </div>
        </div>
      </template>

      <template #search>
        <div class="search-bar-container">
          <div class="glass-search-bar">
            <el-select
              v-model="search_type"
              class="search-select no-border"
              @change="search_type_change"
              :teleported="false"
            >
              <el-option :label="$t('common.creator')" value="create_user" />
              <el-option :label="$t('common.name')" value="name" />
              <el-option :label="$t('views.application.type')" value="type" />
            </el-select>

            <div class="divider-vertical"></div>

            <div class="flex-1">
              <el-input
                v-if="search_type === 'name'"
                v-model="search_form.name"
                @change="searchHandle"
                :placeholder="$t('common.searchBar.placeholder')"
                class="search-input no-border"
                clearable
              >
                <template #prefix>
                  <el-icon class="search-icon"><Search /></el-icon>
                </template>
              </el-input>

              <el-select
                v-else-if="search_type === 'create_user'"
                v-model="search_form.create_user"
                @change="searchHandle"
                filterable
                clearable
                class="search-input no-border w-full"
                :placeholder="$t('common.searchBar.placeholder')"
              >
                <el-option v-for="u in user_options" :key="u.id" :value="u.id" :label="u.nick_name" />
              </el-select>

              <el-select
                v-else-if="search_type === 'type'"
                v-model="search_form.type"
                @change="searchHandle"
                clearable
                class="search-input no-border w-full"
                :placeholder="$t('common.searchBar.placeholder')"
              >
                <el-option :label="$t('views.application.simple')" value="SIMPLE" />
                <el-option :label="$t('views.application.workflow')" value="WORK_FLOW" />
              </el-select>
            </div>

            <el-button v-if="hasSearchValue" @click="clearSearch" text circle class="clear-btn">
              <el-icon><Close /></el-icon>
            </el-button>
             <el-button type="primary" class="search-btn" circle @click="searchHandle">
                <el-icon><Search /></el-icon>
             </el-button>
          </div>
        </div>
      </template>

      <div class="application-content">
        <InfiniteScroll
          v-if="safeApplicationList.length > 0"
          :size="applicationList.length"
          :total="paginationConfig.total"
          :page_size="paginationConfig.page_size"
          :current_page="paginationConfig.current_page"
          @load="getList"
          :loading="loading"
          class="scroll-container"
        >
          <el-row :gutter="24" class="w-full">
            <template v-for="(item, index) in safeApplicationList" :key="item.id || index">
              <el-col
                v-if="item.resource_type === 'folder'"
                :xs="24" :sm="12" :md="12" :lg="8" :xl="6"
                class="grid-mb"
              >
                <div class="modern-card folder-card" @click="clickFolder(item)">
                  <div class="card-main">
                    <div class="folder-icon-box">
                      <AppIcon iconName="app-folder" style="font-size: 28px"></AppIcon>
                    </div>
                    <div class="card-texts">
                      <div class="card-title text-ellipsis">{{ item.name }}</div>
                      <div class="card-sub text-ellipsis">
                         {{ $t('common.creator') }}: {{ item.nick_name }}
                      </div>
                    </div>
                  </div>
                </div>
              </el-col>

              <el-col 
                v-else 
                :xs="24" :sm="12" :md="12" :lg="8" :xl="6" 
                class="grid-mb"
              >
                <div class="modern-card app-card" @click="goApp(item)">
                  <div class="card-header-row">
                    <div class="app-icon-container" :class="getApplicationCardIconClass(item)">
                       <img
                        v-if="item?.icon && item.icon !== './favicon.ico'"
                        :src="resetUrl(item.icon)"
                        alt=""
                        @error="(e: any) => { e.target.src = isWorkFlow(item?.type) ? iconWorkflowSvg : iconSimpleSvg; e.target.onerror = null }"
                      />
                      <img
                        v-else
                        :src="isWorkFlow(item?.type) ? iconWorkflowSvg : iconSimpleSvg"
                        alt=""
                      />
                    </div>
                    <div class="card-tags">
                        <span v-if="isWorkFlow(item.type)" class="mini-badge purple">
                           {{ $t('views.application.workflow') }}
                        </span>
                        <span v-else class="mini-badge blue">
                           {{ $t('views.application.simple') }}
                        </span>
                    </div>
                  </div>

                  <div class="card-body">
                    <div class="card-title text-ellipsis" :title="item.name">{{ item.name }}</div>
                    <div class="card-desc" :title="item.desc">{{ item.desc || $t('components.noDesc') }}</div>
                  </div>

                  <div class="card-footer-row">
                    <div class="user-info">
                       <el-avatar :size="20" class="user-avatar-mini" :style="{ backgroundColor: stringToColor(item.nick_name) }">
                          {{ item.nick_name?.[0]?.toUpperCase() }}
                       </el-avatar>
                       <span class="user-name">{{ item.nick_name }}</span>
                    </div>
                    <div class="status-indicator" :class="{ 'published': item.is_publish }">
                       <span class="dot"></span>
                       {{ item.is_publish ? $t('views.application.status.published') : $t('views.application.status.unpublished') }}
                    </div>
                  </div>

                  <div class="hover-actions" @click.stop>
                      <el-dropdown trigger="click" placement="bottom-end">
                        <div class="more-btn">
                          <el-icon><MoreFilled /></el-icon>
                        </div>
                        <template #dropdown>
                          <el-dropdown-menu class="modern-dropdown">
                            <el-dropdown-item @click="handleToChat(item)">
                              <AppIcon iconName="app-create-chat" class="mr-8"></AppIcon>
                              {{ $t('views.application.operation.toChat') }}
                            </el-dropdown-item>
                            <el-dropdown-item @click="handleIconSetting(item)">
                              <el-icon class="mr-8"><PictureFilled /></el-icon>
                              {{ $t('views.application.operation.iconSetting') }}
                            </el-dropdown-item>
                            <el-dropdown-item @click="handleCopy(item)">
                              <AppIcon iconName="app-copy" class="mr-8"></AppIcon>
                              {{ $t('common.copy') }}
                            </el-dropdown-item>
                            <el-dropdown-item divided @click="handleExport(item)">
                              <AppIcon iconName="app-export" class="mr-8"></AppIcon>
                              {{ $t('common.export') }}
                            </el-dropdown-item>
                            <el-dropdown-item divided class="danger-item" @click="handleDelete(item)">
                              <el-icon class="mr-8"><Delete /></el-icon>
                              {{ $t('common.delete') }}
                            </el-dropdown-item>
                          </el-dropdown-menu>
                        </template>
                      </el-dropdown>
                   </div>
                </div>
              </el-col>
            </template>
          </el-row>
        </InfiniteScroll>

        <el-empty v-else :image-size="200" :description="$t('common.noData')" />
      </div>
    </ContentContainer>

    <CreateApplicationDialog ref="CreateApplicationDialogRef" />
    <CopyApplicationDialog ref="CopyApplicationDialogRef" />

    <el-dialog
      v-model="iconDialogVisible"
      :title="$t('views.application.operation.iconSetting')"
      width="480px"
      append-to-body
      class="modern-dialog"
      @closed="onIconDialogClosed"
    >
      <div class="icon-setting-container">
        <div class="app-name-preview">{{ iconForm.applicationName }}</div>
        
        <div class="upload-section">
          <div class="preview-box">
             <div class="preview-bg" :class="getApplicationCardIconClass(iconFormDisplayItem)">
                <img
                  v-if="iconFormDisplayItem.icon && iconFormDisplayItem.icon !== './favicon.ico'"
                  :src="resetUrl(iconFormDisplayItem.icon)"
                  class="preview-img"
                  @error="(e: any) => { e.target.src = isWorkFlow(iconFormDisplayItem.type) ? iconWorkflowSvg : iconSimpleSvg; e.target.onerror = null }"
                />
                <img
                  v-else
                  :src="isWorkFlow(iconFormDisplayItem.type) ? iconWorkflowSvg : iconSimpleSvg"
                  class="preview-img"
                />
             </div>
          </div>
          
          <div class="upload-controls">
            <el-upload
              :auto-upload="false"
              :show-file-list="false"
              accept=".jpg,.jpeg,.png,.svg,.webp"
              :on-change="onIconFileChange"
              class="w-full"
            >
              <el-button class="w-full" type="primary" plain :loading="iconUploading">
                 <el-icon class="mr-4"><Upload /></el-icon>
                 {{ $t('views.application.iconSetting.upload') }}
              </el-button>
            </el-upload>
            <el-button v-if="iconForm.iconUrl" link type="danger" @click="resetIconToDefault">
              {{ $t('common.reset') }}
            </el-button>
             <div class="upload-tip">{{ $t('views.application.iconSetting.tip') }}</div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="iconDialogVisible = false" class="rounded-btn">{{ $t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="iconSaving" @click="submitIconSetting" class="rounded-btn">{{ $t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
  </LayoutContainer>
</template>

<script lang="ts" setup>
import { onMounted, ref, reactive, computed, nextTick } from 'vue'
import { Refresh, Delete, Upload, PictureFilled, MoreFilled, SuccessFilled, Clock, Search, Close } from '@element-plus/icons-vue'
import CreateApplicationDialog from '@/views/application/component/CreateApplicationDialog.vue'
import CopyApplicationDialog from '@/views/application/component/CopyApplicationDialog.vue'
import ApplicationApi from '@/api/application/application'
import { MsgSuccess, MsgConfirm, MsgError } from '@/utils/message'
import useStore from '@/stores'
import { t } from '@/locales'
import { useRouter, useRoute } from 'vue-router'
import { isWorkFlow } from '@/utils/application'
import { resetUrl } from '@/utils/common'
import iconSimpleSvg from '@/assets/application/icon_app_simple.svg'
import iconWorkflowSvg from '@/assets/application/icon_app_workflow.svg'
import { dateFormat } from '@/utils/time'
import permissionMap from '@/permission'
import WorkspaceApi from '@/api/workspace/workspace'

const router = useRouter()
const route = useRoute()

// --- 辅助函数：根据字符串生成颜色 ---
const stringToColor = (str: string) => {
  if(!str) return '#ccc'
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash);
  }
  const c = (hash & 0x00ffffff).toString(16).toUpperCase();
  return '#' + '00000'.substring(0, 6 - c.length) + c;
}

const apiType = computed<'workspace'>(() => {
  return 'workspace'
})
const permissionPrecise = computed(() => {
  return permissionMap['application'][apiType.value]
})

const { folder, application, user, common } = useStore()

const loading = ref(false)

const search_type = ref('name')
const search_form = ref<any>({
  name: '',
  create_user: '',
  type: '',
})

// 计算是否有搜索值，用于显示清除按钮
const hasSearchValue = computed(() => {
    return !!search_form.value[search_type.value];
})

const user_options = ref<any[]>([])

const paginationConfig = reactive({
  current_page: 1,
  page_size: 30,
  total: 0,
})

const applicationStats = ref({
  total: 0,
  published: 0,
  draft: 0
})

const currentFilter = ref('')

const applicationList = ref<any[]>([])

const safeApplicationList = computed(() => {
  return Array.isArray(applicationList.value) ? applicationList.value : []
})

const CopyApplicationDialogRef = ref()

function openImportDialog() {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.mk,.json,.zip'
  input.onchange = (e: any) => {
    const file = e.target.files[0]
    if (file) {
      importApplication(file)
    }
  }
  input.click()
}

function clearFilter() {
  currentFilter.value = ''
  searchHandle()
}

function clearSearch() {
  search_form.value = { name: '', create_user: '', type: '' }
  search_type.value = 'name'
  searchHandle()
}

function refreshApplicationList() {
  paginationConfig.current_page = 1
  applicationList.value = []
  getList()
}

const goApp = (item: any) => {
  const route = get_route(item)
  router.push({ path: route })
}

const get_route = (item: any) => {
  if (item.type === 'WORK_FLOW') {
    return `/application/${item.id}/workflow`
  } else {
    return `/application/${item.id}/${item.type}/setting`
  }
}

const CreateApplicationDialogRef = ref()

const iconDialogVisible = ref(false)
const iconForm = ref<{ applicationId: string | null; applicationName: string; iconUrl: string }>({
  applicationId: null,
  applicationName: '',
  iconUrl: '',
})
const iconPreviewUrl = ref<string>('')
const iconFormDisplayItem = computed(() => ({
  type: applicationList.value.find((a) => a.id === iconForm.value.applicationId)?.type ?? 'SIMPLE',
  icon: iconPreviewUrl.value || iconForm.value.iconUrl,
}))
const iconUploading = ref(false)
const iconSaving = ref(false)

const ICON_MAX_SIZE = 2 * 1024 * 1024 // 2MB
const ICON_ACCEPT_TYPES = ['image/jpeg', 'image/png', 'image/svg+xml', 'image/webp']

function getApplicationCardIconClass(item: any) {
  const useDefault = !item?.icon || item.icon === './favicon.ico'
  if (!useDefault) {
    return 'avatar-custom-icon'
  }
  return isWorkFlow(item?.type) ? 'avatar-purple' : 'avatar-blue'
}

function openCreateDialog(type?: string) {
  CreateApplicationDialogRef.value.open(type)
}

const search_type_change = () => {
  search_form.value = { name: '', create_user: '', type: '' }
}

function getAccessToken(id: string) {
  const app = applicationList.value.find((app) => app.id === id)
  if (!app) return
  
  app.work_flow?.nodes?.filter((v: any) => v.id === 'base-node')
    .forEach((v: any) => {
      apiInputParams.value = v.properties.api_input_field_list
        ? v.properties.api_input_field_list.map((v: any) => {
            return {
              name: v.variable,
              value: v.default_value,
            }
          })
        : v.properties.input_field_list
          ? v.properties.input_field_list
              .filter((v: any) => v.assignment_method === 'api_input')
              .map((v: any) => {
                return {
                  name: v.variable,
                  value: v.default_value,
                }
              })
          : []
    })
  
  const apiParams = mapToUrlParams(apiInputParams.value)
    ? '?' + mapToUrlParams(apiInputParams.value)
    : ''
  
  application.asyncGetAccessToken(id, loading).then((res: any) => {
    if (!res?.data?.access_token) {
      MsgError(t('views.application.operation.getTokenFailed') || '获取访问令牌失败')
      return
    }
    const chatKey = `chat_app_${res.data.access_token}`
    const completeAppInfo = {
      ...app,
      tts_type: app.tts_type || 'BROWSER',
      tts_autoplay: app.tts_autoplay || false,
      stt_model_enable: false,
      tts_model_enable: false,
      model_params_setting: app.model_params_setting || {},
      knowledge_setting: app.knowledge_setting || {
        top_n: 3,
        similarity: 0.6,
        max_paragraph_char_number: 5000,
        search_mode: 'embedding',
        no_references_setting: {
          status: 'ai_questioning',
          value: '{question}',
        },
      },
      model_setting: app.model_setting || {
        prompt: '请根据以下信息回答问题：{data}\n\n问题：{question}',
        system: '你是一个有用的AI助手',
        no_references_prompt: '{question}',
        reasoning_content_enable: false,
      }
    }
    localStorage.setItem(chatKey, JSON.stringify(completeAppInfo))
    const chatUrl = `${window.location.origin}/chat/${res.data.access_token}${apiParams}`
    window.open(chatUrl)
  }).catch((error: any) => {
    const msg = error?.response?.data?.message || error?.message || t('views.application.operation.getTokenFailed') || '获取访问令牌失败，请稍后重试'
    MsgError(msg)
  })
}

const apiInputParams = ref([])

function copyApplication(row: any) {
  application.asyncGetApplicationDetail(row.id, loading).then((res: any) => {
    if (res?.data) {
      CopyApplicationDialogRef.value.open(
        { ...res.data, model_id: res.data.model },
        'default',
      )
    }
  })
}

function mapToUrlParams(map: any[]) {
  const params = new URLSearchParams()
  map.forEach((item) => {
    params.append(encodeURIComponent(item.name), encodeURIComponent(item.value))
  })
  return params.toString()
}

function deleteApplication(row: any) {
  MsgConfirm(
    // @ts-ignore
    `${t('views.application.delete.confirmTitle')}${row.name} ?`,
    t('views.application.delete.confirmMessage'),
    {
      confirmButtonText: t('common.confirm'),
      cancelButtonText: t('common.cancel'),
      confirmButtonClass: 'danger',
    },
  )
    .then(() => {
      ApplicationApi.delApplication(row.id, loading).then(() => {
        const index = applicationList.value.findIndex((v) => v.id === row.id)
        applicationList.value.splice(index, 1)
        MsgSuccess(t('common.deleteSuccess'))
        updateApplicationStats()
      })
    })
    .catch(() => {})
}

const exportApplication = (application: any) => {
  loading.value = true
  ApplicationApi.exportApplication(application.id, application.name, loading)
    .then((res: any) => {
      const payload = res?.data
      if (!payload) {
        MsgError('导出失败：无数据')
        return
      }
      const jsonStr = JSON.stringify(payload, null, 2)
      const blob = new Blob([jsonStr], { type: 'application/json' })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${application.name || 'application'}.mk`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      MsgSuccess(t('common.exportSuccess') || '导出成功')
    })
    .catch((error: any) => {
      if (error?.response?.status === 403) {
        MsgError('权限不足，无法导出应用')
      } else if (error?.response?.status === 404) {
        MsgError('应用不存在或已被删除')
      } else if (error?.response?.data?.message) {
        MsgError(`导出失败: ${error.response.data.message}`)
      } else {
        MsgError('导出失败，请稍后重试')
      }
    })
    .finally(() => {
      loading.value = false
    })
}

const importApplication = (file: any) => {
  const formData = new FormData()
  formData.append('file', file.raw || file, file.name)
  ApplicationApi.importApplication('default', formData, loading)
    .then(async (res: any) => {
      if (res?.data) {
        applicationList.value = []
        user.profile()
        MsgSuccess(t('common.importSuccess'))
        getList()
        updateApplicationStats()
      }
    })
    .catch((e) => {
      if (e.code === 400) {
        MsgConfirm(t('common.tip'), t('views.application.tip.professionalMessage'), {
          cancelButtonText: t('common.confirm'),
          confirmButtonText: t('common.professional'),
        }).then(() => {
          window.open('', '_blank')
        })
      }
    })
}

function updateApplicationStats() {
  const total = applicationList.value.length
  const published = applicationList.value.filter(app => app.is_publish).length
  const draft = total - published
  
  applicationStats.value = {
    total,
    published,
    draft
  }
}

function searchHandle() {
  paginationConfig.current_page = 1
  applicationList.value = []
  getList()
}

function clickFolder(item: any) {
  router.push('/application')
}

function getList() {
  const params: any = {
    folder_id: 'default',
  }
  if (search_form.value[search_type.value]) {
    params[search_type.value] = search_form.value[search_type.value]
  }
  
  if (search_form.value[search_type.value]) {
    currentFilter.value = `${search_type.value === 'name' ? '名称' : search_type.value === 'create_user' ? '创建者' : '类型'}: ${search_form.value[search_type.value]}`
  }
  
  ApplicationApi.getApplication(paginationConfig, params, loading).then((res) => {
    paginationConfig.total = res.data.total
    const records = Array.isArray(res.data.records) ? res.data.records : []
    if (!Array.isArray(applicationList.value)) {
      applicationList.value = []
    }
    applicationList.value = [...applicationList.value, ...records]
    
    updateApplicationStats()
  }).catch((error) => {
    applicationList.value = []
    updateApplicationStats()
  })
}

function handleToChat(item: any) {
  getAccessToken(item.id)
}

function handleIconSetting(item: any) {
  const currentIcon = item?.icon && item.icon !== './favicon.ico' ? item.icon : ''
  iconForm.value = {
    applicationId: item.id,
    applicationName: item.name,
    iconUrl: currentIcon,
  }
  iconPreviewUrl.value = currentIcon
  iconDialogVisible.value = true
}

function onIconDialogClosed() {
  iconForm.value.applicationId = null
  iconForm.value.applicationName = ''
  iconForm.value.iconUrl = ''
  iconPreviewUrl.value = ''
}

function resetIconToDefault() {
  iconForm.value.iconUrl = ''
  iconPreviewUrl.value = ''
}

function onIconFileChange(uploadFile: { raw: File } | null) {
  if (!uploadFile?.raw) return
  const file = uploadFile.raw
  if (!ICON_ACCEPT_TYPES.includes(file.type)) {
    MsgError(t('views.application.iconSetting.typeError'))
    return
  }
  if (file.size > ICON_MAX_SIZE) {
    MsgError(t('views.application.iconSetting.sizeError'))
    return
  }
  const id = iconForm.value.applicationId
  if (!id) return
  
  const reader = new FileReader()
  reader.onload = (e) => {
    iconPreviewUrl.value = e.target?.result as string
  }
  reader.readAsDataURL(file)
  
  iconUploading.value = true
  ApplicationApi.postUploadFile(file, id, 'APPLICATION', loading)
    .then((res: any) => {
      const url = res?.data
      const base = window.MindWord?.prefix ? `/${window.MindWord.prefix}` : ''
      const apiPrefix = base ? `${base}/admin/api` : '/admin/api'
      let finalUrl = ''
      if (typeof url === 'string') {
        finalUrl = url.startsWith('/oss/') ? `${apiPrefix}${url}` : url
      } else if (url?.id) {
        finalUrl = `${apiPrefix}/oss/file/${url.id}`
      } else {
        MsgError('上传返回格式异常')
        return
      }
      iconForm.value.iconUrl = finalUrl
      iconPreviewUrl.value = finalUrl
      MsgSuccess(t('common.uploadSuccess'))
    })
    .catch((e: any) => {
      iconPreviewUrl.value = ''
      MsgError(e?.response?.data?.message || e?.message || t('common.uploadFailed'))
    })
    .finally(() => {
      iconUploading.value = false
    })
}

function submitIconSetting() {
  const id = iconForm.value.applicationId
  if (!id) return
  const app = applicationList.value.find((a) => a.id === id)
  const iconToSave = iconForm.value.iconUrl?.trim() || './favicon.ico'
  iconSaving.value = true
  ApplicationApi.putApplication(id, { icon: iconToSave }, loading)
    .then(() => {
      if (app) app.icon = iconToSave
      MsgSuccess(t('common.saveSuccess') || '保存成功')
      iconDialogVisible.value = false
    })
    .catch((e: any) => {
      MsgError(e?.response?.data?.message || e?.message || '保存失败')
    })
    .finally(() => {
      iconSaving.value = false
    })
}

function handleCopy(item: any) {
  copyApplication(item)
}

function handleExport(item: any) {
  exportApplication(item)
}

function handleDelete(item: any) {
  deleteApplication(item)
}

onMounted(() => {
  nextTick(() => {
    getList()
    WorkspaceApi.getAllMemberList(user.getWorkspaceId(), loading).then((res) => {
      user_options.value = res.data
    })
  })
})
</script>

<style lang="scss" scoped>
// 定义 Gemini 风格变量
$primary-color: #3370ff;
$primary-light: #e6f0ff;
$bg-color: #f8f9fa;
$card-bg: #ffffff;
$text-main: #1d1c1d;
$text-secondary: #5f6368;
$border-radius: 20px;
$card-radius: 24px;
$shadow-sm: 0 1px 2px rgba(0,0,0,0.05);
$shadow-md: 0 4px 12px rgba(0,0,0,0.08);
$shadow-hover: 0 8px 24px rgba(0,0,0,0.12);

.application-manage {
  background-color: $bg-color;
  height: 100%;

  :deep(.el-main) {
    padding: 0;
  }
}

// 侧边栏重构
.application-sidebar {
  padding: 24px 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: $card-bg;
  border-right: 1px solid #f0f0f0;

  .sidebar-title {
    font-size: 18px;
    font-weight: 700;
    color: $text-main;
    margin-bottom: 24px;
    padding-left: 8px;
  }

  .section-label {
    font-size: 12px;
    font-weight: 600;
    color: #9aa0a6;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 12px;
    padding-left: 8px;
  }

  .create-card {
    position: relative;
    display: flex;
    align-items: center;
    padding: 14px;
    margin-bottom: 12px;
    border-radius: 16px;
    background: #f8f9fa;
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    border: 1px solid transparent;
    overflow: hidden;

    .card-glow {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: linear-gradient(90deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0.4) 50%, rgba(255,255,255,0) 100%);
      transform: translateX(-100%);
      transition: transform 0.6s;
    }

    &:hover {
      background: #ffffff;
      box-shadow: $shadow-md;
      transform: translateY(-2px);
      
      .card-glow {
        transform: translateX(100%);
      }
    }

    &.simple-card:hover { border-color: #a7befe; }
    &.workflow-card:hover { border-color: #e5b8f4; }
    
    .create-icon-wrapper {
      width: 44px;
      height: 44px;
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      margin-right: 14px;
      flex-shrink: 0;
      
      img, .el-icon {
        width: 24px;
        height: 24px;
      }

      &.blue-gradient { background: linear-gradient(135deg, #e0eaff 0%, #f0f4ff 100%); img { width: 28px; } }
      &.purple-gradient { background: linear-gradient(135deg, #f3e5f5 0%, #fce4ec 100%); img { width: 28px; } }
      &.green-gradient { 
        background: linear-gradient(135deg, #e8f5e9 0%, #f1f8e9 100%);
        color: #4caf50;
        font-size: 24px;
      }
    }

    .create-info {
      overflow: hidden;
      .create-title {
        font-size: 14px;
        font-weight: 600;
        color: $text-main;
        margin-bottom: 2px;
      }
      .create-desc {
        font-size: 11px;
        color: $text-secondary;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
    }
  }

  .sidebar-divider {
    margin: 24px 0;
    border-color: #f0f0f0;
  }

  .stats-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;

    .stats-box {
      background: #f8f9fa;
      border-radius: 12px;
      padding: 12px 4px;
      text-align: center;
      
      .stats-num {
        font-size: 18px;
        font-weight: 700;
        color: $text-main;
        margin-bottom: 4px;
      }
      .stats-name {
        font-size: 10px;
        color: #80868b;
      }

      &.success .stats-num { color: #34a853; }
      &.warning .stats-num { color: #fbbc04; }
    }
  }
}

// 主内容区
.main-container {
  padding: 0 20px 100px;
  background: transparent;
}

.application-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 0 16px;

  .page-title {
    font-size: 24px;
    font-weight: 600;
    color: $text-main;
    margin: 0;
  }
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .icon-btn {
    border: none;
    font-size: 18px;
    color: $text-secondary;
    &:hover { color: $primary-color; background: $primary-light; }
  }
}

// 搜索栏 - 悬浮胶囊样式
.search-bar-container {
  margin-bottom: 32px;
  display: flex;
  justify-content: center;

  .glass-search-bar {
    width: 100%;
    max-width: 800px;
    height: 56px;
    background: $card-bg;
    border-radius: 28px;
    box-shadow: 0 2px 12px rgba(0,0,0,0.06);
    display: flex;
    align-items: center;
    padding: 0 8px 0 24px;
    transition: box-shadow 0.3s;
    border: 1px solid transparent;

    &:focus-within {
      box-shadow: 0 4px 20px rgba(51, 112, 255, 0.15);
      border-color: rgba(51, 112, 255, 0.2);
    }

    .divider-vertical {
      width: 1px;
      height: 24px;
      background: #e0e0e0;
      margin: 0 12px;
    }

    .search-select {
      width: 100px;
      :deep(.el-input__wrapper) { box-shadow: none !important; padding: 0; }
      :deep(.el-input__inner) { font-weight: 600; color: $text-main; }
    }

    .search-input {
      :deep(.el-input__wrapper) { box-shadow: none !important; background: transparent; padding-left: 0; }
      :deep(.el-input__inner) { font-size: 15px; }
      .search-icon { font-size: 18px; color: #9aa0a6; margin-right: 8px; }
    }
    
    .clear-btn { margin-right: 4px; color: #9aa0a6; &:hover { color: $text-main; background: #f1f3f4; } }
    .search-btn {
       width: 40px; height: 40px;
       flex-shrink: 0;
       background-color: $primary-color;
       border: none;
       &:hover { background-color: lighten($primary-color, 5%); }
    }
  }
}

// 现代卡片样式
.modern-card {
  background: $card-bg;
  border-radius: $card-radius;
  border: 1px solid rgba(0,0,0,0.03);
  box-shadow: $shadow-sm;
  padding: 20px;
  height: 100%;
  cursor: pointer;
  position: relative;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  display: flex;
  flex-direction: column;

  &:hover {
    transform: translateY(-4px);
    box-shadow: $shadow-hover;
    
    .hover-actions {
      opacity: 1;
      transform: translateY(0);
    }
  }

  &.folder-card {
    display: flex;
    align-items: center;
    min-height: 100px;
    
    .card-main {
      display: flex;
      align-items: center;
      width: 100%;
      gap: 16px;
    }
    .folder-icon-box {
      width: 56px; height: 56px;
      background: #fff8e1;
      border-radius: 16px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #ffb300;
    }
    .card-texts {
      flex: 1; min-width: 0;
      .card-title { font-size: 16px; font-weight: 600; color: $text-main; margin-bottom: 4px; }
      .card-sub { font-size: 12px; color: $text-secondary; }
    }
  }
}

// 应用卡片内部
.app-card {
  .card-header-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 16px;

    .app-icon-container {
      width: 48px; height: 48px;
      border-radius: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
      
      img { width: 100%; height: 100%; object-fit: cover; }
      
      &.avatar-blue { background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); padding: 10px; }
      &.avatar-purple { background: linear-gradient(135deg, #f3e5f5 0%, #e1bee7 100%); padding: 10px; }
      &.avatar-custom-icon { background: #f5f5f5; border: 1px solid #eee; }
    }

    .mini-badge {
      font-size: 10px;
      padding: 4px 8px;
      border-radius: 12px;
      font-weight: 600;
      &.purple { background: #f3e5f5; color: #9c27b0; }
      &.blue { background: #e3f2fd; color: #1976d2; }
    }
  }

  .card-body {
    flex: 1;
    margin-bottom: 20px;
    .card-title { font-size: 16px; font-weight: 700; color: $text-main; margin-bottom: 8px; line-height: 1.4; }
    .card-desc { font-size: 13px; color: $text-secondary; line-height: 1.5; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; height: 40px; }
  }

  .card-footer-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1px solid #f5f5f5;
    padding-top: 12px;
    font-size: 12px;

    .user-info {
      display: flex;
      align-items: center;
      gap: 6px;
      .user-avatar-mini { font-size: 10px; color: #fff; }
      .user-name { color: $text-secondary; max-width: 80px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    }

    .status-indicator {
      display: flex;
      align-items: center;
      gap: 6px;
      color: #9aa0a6;
      
      .dot { width: 6px; height: 6px; border-radius: 50%; background: #dadce0; }
      
      &.published {
        color: #34a853;
        .dot { background: #34a853; box-shadow: 0 0 0 2px rgba(52,168,83,0.1); }
      }
    }
  }

  .hover-actions {
    position: absolute;
    top: 16px;
    right: 16px;
    opacity: 0;
    transform: translateY(5px);
    transition: all 0.2s ease;
    
    .more-btn {
      width: 28px; height: 28px;
      border-radius: 50%;
      background: rgba(255,255,255,0.9);
      display: flex; align-items: center; justify-content: center;
      color: $text-secondary;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
      &:hover { color: $primary-color; background: #fff; }
    }
  }
}

// 通用样式
.text-ellipsis {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

// Dialog 美化
.icon-setting-container {
  display: flex; flex-direction: column; align-items: center; padding: 10px 0;
  .app-name-preview { font-size: 16px; font-weight: 600; margin-bottom: 24px; color: $text-main; }
  .upload-section { display: flex; gap: 24px; width: 100%; }
  
  .preview-box {
    width: 100px; height: 100px; flex-shrink: 0;
    .preview-bg {
      width: 100%; height: 100%; border-radius: 20px;
      display: flex; align-items: center; justify-content: center;
      &.avatar-blue { background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); padding: 20px; }
      &.avatar-purple { background: linear-gradient(135deg, #f3e5f5 0%, #e1bee7 100%); padding: 20px; }
      &.avatar-custom-icon { border: 1px solid #eee; }
      .preview-img { width: 100%; height: 100%; object-fit: contain; }
    }
  }
  
  .upload-controls {
    flex: 1; display: flex; flex-direction: column; gap: 12px; justify-content: center;
    .upload-tip { font-size: 12px; color: #9aa0a6; line-height: 1.4; }
  }
}

:deep(.modern-dropdown) {
  border-radius: 12px; padding: 8px; border: none; box-shadow: $shadow-md;
  .el-dropdown-menu__item {
    border-radius: 8px; margin-bottom: 2px; padding: 10px 16px;
    &:hover { background: #f5f5f5; color: $primary-color; }
    &.danger-item { color: #f56c6c; &:hover { background: #fef0f0; } }
  }
}

.scroll-container {
  overflow-x: hidden;
  padding-bottom: 10px;
}

/* 解决卡片重叠的关键 CSS */
.grid-mb {
  margin-bottom: 47px;
}
</style>

<style lang="scss">
/* 图标设置弹窗 - 非 scoped 样式，确保 append-to-body 弹窗正确渲染 */
.modern-dialog {
  border-radius: 16px !important;
  overflow: hidden;

  .el-dialog__header {
    padding: 20px 24px;
    margin: 0;
    border-bottom: 1px solid #f0f0f0;
    .el-dialog__title {
      font-weight: 700;
      font-size: 16px;
    }
  }

  .el-dialog__body {
    padding: 24px;
  }

  .el-dialog__footer {
    padding: 16px 24px;
    border-top: 1px solid #f0f0f0;
  }

  .icon-setting-container {
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 10px 0;

    .app-name-preview {
      font-size: 16px;
      font-weight: 600;
      margin-bottom: 24px;
      color: #1d1c1d;
    }

    .upload-section {
      display: flex;
      gap: 24px;
      width: 100%;
    }

    .preview-box {
      width: 100px;
      height: 100px;
      flex-shrink: 0;

      .preview-bg {
        width: 100%;
        height: 100%;
        border-radius: 20px;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;

        &.avatar-blue {
          background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%);
          padding: 20px;
        }
        &.avatar-purple {
          background: linear-gradient(135deg, #f3e5f5 0%, #e1bee7 100%);
          padding: 20px;
        }
        &.avatar-custom-icon {
          border: 1px solid #eee;
          background: #f5f5f5;
        }

        .preview-img {
          width: 100%;
          height: 100%;
          object-fit: contain;
        }
      }
    }

    .upload-controls {
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 12px;
      justify-content: center;

      .upload-tip {
        font-size: 12px;
        color: #9aa0a6;
        line-height: 1.4;
      }
    }
  }
}
</style>