<template>
  <div class="breadcrumb-pill flex align-center">
    <back-button :to="toBackPath" class="back-btn mr-4"></back-button>
    
    <div class="breadcrumb-content flex align-center">
      <el-avatar
        v-if="isApplication"
        shape="square"
        :size="20"
        class="breadcrumb-icon mr-8"
      >
        <img :src="resetUrl(current?.icon, resetUrl('./favicon.ico'))" alt="" />
      </el-avatar>
      
      <LogoIcon
        v-else-if="isApplication"
        height="20px"
        width="20px"
        class="breadcrumb-icon mr-8"
      />
      <KnowledgeIcon v-else-if="isKnowledge" :type="current?.type" class="breadcrumb-icon mr-8" />

      <div class="breadcrumb-text ellipsis" :title="current?.name">{{ current?.name }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { onBeforeRouteLeave, useRouter, useRoute } from 'vue-router'
import { resetUrl } from '@/utils/common'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'
import useStore from '@/stores'
const { common, application } = useStore()
const route = useRoute()

const {
  meta: { activeMenu },
  params: { id, folderId },
  query: { isShared, type },
} = route as any

const apiType = computed(() => {
  if (route.path.includes('shared')) {
    return 'systemShare'
  } else if (route.path.includes('resource-management') || type === 'systemManage') {
    return 'systemManage'
  } else {
    return 'workspace'
  }
})

const shareDisabled = computed(() => {
  return folderId === 'share' || isShared === 'true'
})

onBeforeRouteLeave((to, from) => {
  common.saveBreadcrumb(null)
})

const loading = ref(false)

const current = ref<any>(null)

const isApplication = computed(() => {
  return activeMenu.includes('application')
})
const isKnowledge = computed(() => {
  return activeMenu.includes('knowledge')
})

const toBackPath = computed(() => {
  if (route.path.includes('shared')) {
    return '/system/shared' + activeMenu
  } else if (route.path.includes('resource-management') || type === 'systemManage') {
    return '/system/resource-management' + activeMenu
  } else {
    return activeMenu
  }
})

function getKnowledgeDetail() {
  loading.value = true
  loadSharedApi({ type: 'knowledge', isShared: shareDisabled.value, systemType: apiType.value })
    .getKnowledgeDetail(id)
    .then((res: any) => {
      current.value = res.data
      loading.value = false
    })
    .catch(() => {
      loading.value = false
    })
}

function getApplicationDetail() {
  loading.value = true
  application
    .asyncGetApplicationDetail(id)
    .then((res: any) => {
      current.value = res.data
      loading.value = false
    })
    .catch(() => {
      loading.value = false
    })
}

onMounted(() => {
  if (isKnowledge.value) {
    getKnowledgeDetail()
  } else if (isApplication.value) {
    getApplicationDetail()
  }
})
</script>

<style scoped lang="scss">
.breadcrumb-pill {
  display: inline-flex;
  align-items: center;
  margin: 16px 0 16px 24px;
  padding: 6px 16px 6px 8px;
  background-color: #f0f4f9; /* Gemini 浅灰背景 */
  border-radius: 24px; /* 全圆角 */
  transition: all 0.3s ease;

  .back-btn {
    margin-top: 0 !important; /* 修正原有样式 */
  }

  .breadcrumb-icon {
    display: flex;
    align-items: center;
    justify-content: center;
    background: transparent !important;
    
    img, svg {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
  }

  .breadcrumb-text {
    font-size: 14px;
    font-weight: 500;
    color: #1f1f1f;
    max-width: 200px;
  }

  &:hover {
    background-color: #e2e7eb;
  }
}
</style>