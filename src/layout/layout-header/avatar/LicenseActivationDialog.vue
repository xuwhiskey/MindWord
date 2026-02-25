<template>
  <el-dialog
    v-model="visible"
    title="升级 Pro 企业版"
    width="480px"
    :close-on-click-modal="false"
    class="license-dialog"
  >
    <div class="license-dialog-body">
      <!-- 设备指纹展示 -->
      <div class="device-id-section">
        <span class="device-label">设备指纹：</span>
        <code class="device-id-value">{{ deviceId || '加载中...' }}</code>
        <el-button
          text
          size="small"
          @click="copyDeviceId"
          :disabled="!deviceId"
          style="margin-left: 4px;"
        >
          复制
        </el-button>
      </div>
      <p class="device-hint">请将设备指纹发送给管理员以获取授权码</p>

      <div class="dropdown-divider" style="margin: 12px 0;"></div>

      <p class="license-hint">请输入授权码以激活 Pro 企业版功能：</p>
      <el-input
        v-model="licenseKey"
        type="textarea"
        :rows="4"
        placeholder="请粘贴授权码..."
        :disabled="activating"
      />
      <el-alert
        v-if="errorMsg"
        :title="errorMsg"
        type="error"
        show-icon
        :closable="false"
        class="mt-12"
      />
      <el-alert
        v-if="successMsg"
        :title="successMsg"
        type="success"
        show-icon
        :closable="false"
        class="mt-12"
      />
    </div>
    <template #footer>
      <el-button @click="visible = false" :disabled="activating">取消</el-button>
      <el-button type="primary" @click="handleActivate" :loading="activating" :disabled="!licenseKey.trim()">
        激活
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { activateLicense, getDeviceId } from '@/api/system/license'
import useStore from '@/stores'
import { ElMessage } from 'element-plus'

const visible = ref(false)
const licenseKey = ref('')
const activating = ref(false)
const errorMsg = ref('')
const successMsg = ref('')
const deviceId = ref('')

const { user } = useStore()

const open = async () => {
  licenseKey.value = ''
  errorMsg.value = ''
  successMsg.value = ''
  activating.value = false
  deviceId.value = ''
  visible.value = true
  // 获取设备指纹
  try {
    const res = await getDeviceId()
    if (res?.data?.device_id) {
      deviceId.value = res.data.device_id
    }
  } catch (e) {
    deviceId.value = '获取失败'
  }
}

const copyDeviceId = () => {
  if (!deviceId.value) return
  navigator.clipboard.writeText(deviceId.value).then(() => {
    ElMessage.success('设备指纹已复制')
  }).catch(() => {
    // Fallback for older browsers
    const textarea = document.createElement('textarea')
    textarea.value = deviceId.value
    document.body.appendChild(textarea)
    textarea.select()
    document.execCommand('copy')
    document.body.removeChild(textarea)
    ElMessage.success('设备指纹已复制')
  })
}

const handleActivate = async () => {
  errorMsg.value = ''
  successMsg.value = ''
  activating.value = true
  try {
    const res = await activateLicense(licenseKey.value.trim())
    if (res.code === 200) {
      successMsg.value = '授权码激活成功！页面即将刷新...'
      await user.fetchSystemProfile()
      setTimeout(() => {
        visible.value = false
        window.location.reload()
      }, 1500)
    } else {
      errorMsg.value = res.message || '激活失败'
    }
  } catch (e: any) {
    errorMsg.value = e?.response?.data?.message || e?.response?.data?.detail || e?.message || '激活失败，请检查授权码'
  } finally {
    activating.value = false
  }
}

defineExpose({ open })
</script>

<style lang="scss" scoped>
.license-dialog-body {
  .device-id-section {
    display: flex;
    align-items: center;
    margin-bottom: 4px;
  }

  .device-label {
    color: #606266;
    font-size: 13px;
    white-space: nowrap;
  }

  .device-id-value {
    font-family: 'Courier New', monospace;
    font-size: 14px;
    font-weight: 600;
    color: #303133;
    background: #f5f7fa;
    padding: 2px 8px;
    border-radius: 4px;
    letter-spacing: 1px;
    user-select: all;
  }

  .device-hint {
    font-size: 12px;
    color: #909399;
    margin: 0;
  }

  .license-hint {
    margin-bottom: 12px;
    color: #606266;
    font-size: 14px;
  }

  .dropdown-divider {
    height: 1px;
    background-color: #e0e3e7;
  }
}

.mt-12 {
  margin-top: 12px;
}
</style>
