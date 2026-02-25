<template>
  <el-dialog
    v-model="resetPasswordDialog"
    :title="$t('views.login.resetPassword')"
    destroy-on-close
    append-to-body
    align-center
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    class="gemini-dialog"
    width="420px"
  >
    <el-form
      class="reset-password-form pt-4"
      ref="resetPasswordFormRef1"
      :model="resetPasswordForm"
      :rules="rules1"
      label-position="top"
    >
      <el-form-item :label="$t('views.login.newPassword')" prop="password">
        <el-input
          type="password"
          class="gemini-input"
          v-model="resetPasswordForm.password"
          :placeholder="$t('views.login.enterPassword')"
          show-password
        />
      </el-form-item>
      <el-form-item :label="$t('views.login.confirmPassword')" prop="re_password">
        <el-input
          type="password"
          class="gemini-input"
          v-model="resetPasswordForm.re_password"
          :placeholder="$t('views.login.enterPassword')"
          show-password
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <div class="dialog-footer">
        <el-button class="gemini-btn" @click="resetPasswordDialog = false">{{ $t('common.cancel') }}</el-button>
        <el-button class="gemini-btn" type="primary" @click="resetPassword">
          {{ $t('common.save') }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
// ... (Script 保持不变)
import { ref } from 'vue'
import type { ResetCurrentUserPasswordRequest } from '@/api/type/user'
import type { FormInstance, FormRules } from 'element-plus'
import * as UserApi from '@/api/user/user'
import useStore from '@/stores'
import { useRouter } from 'vue-router'
import { t } from '@/locales'

const props = defineProps<{ emitConfirm?: boolean }>()
const emit = defineEmits<{ (e: 'confirm', value: ResetCurrentUserPasswordRequest): void }>()
const router = useRouter()
const { login } = useStore()
const resetPasswordDialog = ref<boolean>(false)
const resetPasswordForm = ref<ResetCurrentUserPasswordRequest>({ code: '', password: '', re_password: '' })
const resetPasswordFormRef1 = ref<FormInstance>()
// ... 其他逻辑复用原代码 ...
const rules1 = ref<FormRules<ResetCurrentUserPasswordRequest>>({
  password: [{ required: true, message: t('views.login.enterPassword'), trigger: 'blur' }, { min: 6, max: 20, message: t('views.login.loginForm.password.lengthMessage'), trigger: 'blur' }],
  re_password: [{ required: true, message: t('views.login.loginForm.re_password.requiredMessage'), trigger: 'blur' }, { min: 6, max: 20, message: t('views.login.loginForm.password.lengthMessage'), trigger: 'blur' }, { validator: (rule, value, callback) => { if (resetPasswordForm.value.password != resetPasswordForm.value.re_password) { callback(new Error(t('views.login.loginForm.re_password.validatorMessage'))) } else { callback() } }, trigger: 'blur' }],
})
const open = () => { resetPasswordForm.value = { password: '', re_password: '' }; resetPasswordDialog.value = true; resetPasswordFormRef1.value?.resetFields() }
const resetPassword = () => { resetPasswordFormRef1.value?.validate().then(() => { if (props.emitConfirm) { emit('confirm', resetPasswordForm.value) } else { return UserApi.resetCurrentPassword(resetPasswordForm.value).then(() => { login.logout(); router.push({ name: 'login' }) }) } }) }
const close = () => { resetPasswordDialog.value = false }
defineExpose({ open, close })
</script>

<style lang="scss">
/* 全局覆盖 Element Plus Dialog 样式以适配 Gemini */
.gemini-dialog {
  border-radius: 28px !important;
  box-shadow: 0 24px 48px rgba(0,0,0,0.1) !important;
  
  .el-dialog__header {
    margin-right: 0;
    padding: 24px 24px 0;
    font-weight: 500;
  }
  .el-dialog__body {
    padding: 24px;
  }
  .el-dialog__footer {
    padding: 16px 24px 24px;
  }
  
  .gemini-input .el-input__wrapper {
    border-radius: 8px;
    box-shadow: 0 0 0 1px #dcdfe6 inset;
    &:hover { box-shadow: 0 0 0 1px #c0c4cc inset; }
    &.is-focus { box-shadow: 0 0 0 2px var(--el-color-primary) inset; }
  }
  
  .gemini-btn {
    border-radius: 20px;
    padding: 8px 24px;
  }
}
</style>