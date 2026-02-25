<template>
  <el-popover
    v-model:visible="visible"
    placement="top"
    trigger="hover"
    :popper-style="{ width: 'auto' }"
  >
    <template #default
      ><StatusTable
        v-if="visible"
        :status="status"
        :statusMeta="statusMeta"
        :taskTypeMap="taskTypeMap"
        :stateMap="stateMap"
      ></StatusTable>
    </template>
    <template #reference>
      <span>
        <el-text v-if="isTextStatus">
          <el-icon v-if="status === 'completed'" class="color-success"><SuccessFilled /></el-icon>
          <el-icon v-else-if="status === 'processing' || status === 'vectorizing' || status === 'generating_questions'" class="is-loading color-primary"><Loading /></el-icon>
          <el-icon v-else-if="status === 'failed'" class="color-danger"><CircleCloseFilled /></el-icon>
          <el-icon v-else-if="status === 'pending'" class="is-loading color-primary"><Loading /></el-icon>
          <el-icon v-else-if="status === 'cancelled'" class="color-warning"><WarningFilled /></el-icon>
          <el-icon v-else class="color-info"><InfoFilled /></el-icon>
          {{ getTextStatusDisplay(status) }}
        </el-text>
        <el-text v-else-if="aggStatus?.value === State.SUCCESS || aggStatus?.value === State.REVOKED">
          <el-icon class="color-success"><SuccessFilled /></el-icon>
          {{ stateMap[aggStatus.value](aggStatus.key) }}
        </el-text>
        <el-text v-else-if="aggStatus?.value === State.FAILURE">
          <el-icon class="color-danger"><CircleCloseFilled /></el-icon>
          {{ stateMap[aggStatus.value](aggStatus.key) }}
        </el-text>
        <el-text v-else-if="aggStatus?.value === State.STARTED">
          <el-icon class="is-loading color-primary"><Loading /></el-icon>
          {{ stateMap[aggStatus.value](aggStatus.key) }}
        </el-text>
        <el-text v-else-if="aggStatus?.value === State.PENDING">
          <el-icon class="is-loading color-primary"><Loading /></el-icon>
          {{ stateMap[aggStatus.value](aggStatus.key) }}
        </el-text>
        <el-text v-else-if="aggStatus?.value === State.REVOKE">
          <el-icon class="is-loading color-primary"><Loading /></el-icon>
          {{ stateMap[aggStatus.value](aggStatus.key) }}
        </el-text>
        <el-text v-else class="color-info">
          <el-icon><InfoFilled /></el-icon>
          {{ status || '未知状态' }}
        </el-text>
      </span>
    </template>
  </el-popover>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue'
import { TaskType, State } from '@/utils/status'
import StatusTable from '@/views/document/component/StatusTable.vue'
import { t } from '@/locales'
import { SuccessFilled, CircleCloseFilled, Loading, WarningFilled, InfoFilled } from '@element-plus/icons-vue'

const props = defineProps<{ status: string; statusMeta: any }>()
const visible = ref<boolean>(false)

// 判断是否为文本状态（后端格式）
const isTextStatus = computed(() => {
  if (!props.status) return false
  // 如果状态是纯数字，说明是前端状态码格式
  if (/^\d+$/.test(props.status)) return false
  // 如果是文本状态，返回true
  return true
})

// 获取文本状态的显示文本
const getTextStatusDisplay = (status: string) => {
  const statusMap: Record<string, string> = {
    'completed': t('views.document.fileStatus.COMPLETED'),
    'processing': t('views.document.fileStatus.PROCESSING'),
    'vectorizing': t('views.document.fileStatus.VECTORIZING'),
    'generating_questions': t('views.document.fileStatus.GENERATING_QUESTIONS'),
    'failed': t('views.document.fileStatus.FAILED'),
    'pending': t('views.document.fileStatus.PENDING'),
    'cancelled': t('views.document.fileStatus.CANCELLED'),
    'uploaded': t('views.document.fileStatus.UPLOADED'),
    'queued': t('views.document.fileStatus.QUEUED'),
    'chunking': t('views.document.fileStatus.CHUNKING')
  }
  return statusMap[status] || status
}
const checkList: Array<string> = [
  State.REVOKE,
  State.STARTED,
  State.PENDING,
  State.FAILURE,
  State.REVOKED,
  State.SUCCESS
]
const aggStatus = computed(() => {
  let obj = { key: 0, value: '' }
  if (!props.status) return obj
  for (const i in checkList) {
    const state = checkList[i]
    const index = props.status.indexOf(state)
    if (index > -1) {
      obj = { key: props.status.length - index, value: state }
      break
    }
  }
  return obj
})
const startedMap = {
  [TaskType.EMBEDDING]: t('views.document.fileStatus.EMBEDDING'),
  [TaskType.GENERATE_PROBLEM]: t('views.document.fileStatus.GENERATE'),
  [TaskType.SYNC]: t('views.document.fileStatus.SYNC')
}
const taskTypeMap = {
  [TaskType.EMBEDDING]: t('views.knowledge.setting.vectorization'),
  [TaskType.GENERATE_PROBLEM]: t('views.document.generateQuestion.title'),
  [TaskType.SYNC]: t('views.knowledge.setting.sync')
}
const stateMap: any = {
  [State.PENDING]: (type: number) => t('views.document.fileStatus.PENDING'),
  [State.STARTED]: (type: number) => startedMap[type],
  [State.REVOKE]: (type: number) => t('views.document.fileStatus.REVOKE'),
  [State.REVOKED]: (type: number) => t('views.document.fileStatus.SUCCESS'),
  [State.FAILURE]: (type: number) => t('views.document.fileStatus.FAILURE'),
  [State.SUCCESS]: (type: number) => t('views.document.fileStatus.SUCCESS'),
}
</script>
<style lang="scss" scoped></style>
