<template>
  <login-layout v-if="!loading" v-loading="loading">
    <LoginContainer :subTitle="newDefaultSlogan">
      <h2 class="mb-24">{{ $t('views.login.userRegister') }}</h2>
      <el-form
        class="register-form"
        :rules="rules"
        :model="registerForm"
        ref="registerFormRef"
        @keyup.enter="registerHandle"
      >
        <div class="mb-24">
          <el-form-item prop="username">
            <el-input
              size="large"
              class="input-item"
              v-model="registerForm.username"
              :placeholder="$t('views.login.loginForm.username.placeholder')"
            >
            </el-input>
          </el-form-item>
        </div>
        <div class="mb-24">
          <el-form-item prop="email">
            <el-input
              size="large"
              class="input-item"
              v-model="registerForm.email"
              :placeholder="$t('views.login.loginForm.email.placeholder')"
            >
            </el-input>
          </el-form-item>
        </div>
        <div class="mb-24">
          <el-form-item prop="nick_name">
            <el-input
              size="large"
              class="input-item"
              v-model="registerForm.nick_name"
              :placeholder="$t('views.login.registerForm.nick_name.placeholder')"
            >
            </el-input>
          </el-form-item>
        </div>
        <div class="mb-24">
          <el-form-item prop="password">
            <el-input
              type="password"
              size="large"
              class="input-item"
              v-model="registerForm.password"
              :placeholder="$t('views.login.loginForm.password.placeholder')"
              show-password
            >
            </el-input>
          </el-form-item>
        </div>
        <div class="mb-24">
          <el-form-item prop="re_password">
            <el-input
              type="password"
              size="large"
              class="input-item"
              v-model="registerForm.re_password"
              :placeholder="$t('views.login.loginForm.re_password.placeholder')"
              show-password
            >
            </el-input>
          </el-form-item>
        </div>
        <div class="mb-24">
          <el-form-item prop="code">
            <div class="flex-between w-full">
              <el-input
                size="large"
                class="input-item"
                v-model="registerForm.code"
                :placeholder="$t('views.login.loginForm.captcha.placeholder')"
              >
              </el-input>

              <img
                :src="identifyCode"
                alt=""
                height="38"
                class="ml-8 cursor border border-r-6"
                @click="makeCode"
              />
            </div>
          </el-form-item>
        </div>
      </el-form>

      <el-button
        size="large"
        type="primary"
        class="w-full"
        @click="registerHandle"
        :loading="loading"
      >
        {{ $t('views.login.buttons.register') }}
      </el-button>
      <div class="operate-container flex-between mt-12">
        <el-button
          class="back-login"
          @click="router.push('/login')"
          link
          type="primary"
          icon="ArrowLeft"
        >
          {{ $t('views.login.buttons.backLogin') }}
        </el-button>
      </div>
    </LoginContainer>
  </login-layout>
</template>

<script setup lang="ts">
import { onMounted, ref, onBeforeMount, computed } from 'vue'
import { useRouter } from 'vue-router'
import type { FormInstance, FormRules } from 'element-plus'
import LoginContainer from '@/layout/login-layout/LoginContainer.vue'
import LoginLayout from '@/layout/login-layout/LoginLayout.vue'
import * as loginApi from '@/api/user/login'
import * as userApi from '@/api/user/user'
import { t, getBrowserLang } from '@/locales'
import useStore from '@/stores'
import { useI18n } from 'vue-i18n'
import { MsgSuccess, MsgError } from '@/utils/message.ts'

const router = useRouter()
const { login, user, theme } = useStore()
const { locale } = useI18n({ useScope: 'global' })
const loading = ref<boolean>(false)

const identifyCode = ref<string>('')

const registerFormRef = ref<FormInstance>()
const registerForm = ref({
  username: '',
  email: '',
  nick_name: '',
  password: '',
  re_password: '',
  code: '',  // 改为code以匹配后端API
})

const rules = ref<FormRules>({
  username: [
    {
      required: true,
      message: t('views.login.loginForm.username.requiredMessage'),
      trigger: 'blur',
    },
    {
      min: 4,
      max: 20,
      message: t('views.login.loginForm.username.lengthMessage'),
      trigger: 'blur',
    },
  ],
  email: [
    {
      required: true,
      message: t('views.login.loginForm.email.requiredMessage'),
      trigger: 'blur',
    },
    {
      validator: (rule, value, callback) => {
        const emailRegExp = /^[a-zA-Z0-9_.-]+@[a-zA-Z0-9-]+(\.[a-zA-Z0-9-]+)*\.[a-zA-Z0-9]{2,6}$/
        if (!emailRegExp.test(value) && value != '') {
          callback(new Error(t('views.login.loginForm.email.validatorEmail')))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
  nick_name: [
    {
      required: true,
      message: t('views.login.registerForm.nick_name.requiredMessage'),
      trigger: 'blur',
    },
  ],
  password: [
    {
      required: true,
      message: t('views.login.loginForm.password.requiredMessage'),
      trigger: 'blur',
    },
    {
      min: 6,
      max: 20,
      message: t('views.login.loginForm.password.lengthMessage'),
      trigger: 'blur',
    },
  ],
  re_password: [
    {
      required: true,
      message: t('views.login.loginForm.re_password.requiredMessage'),
      trigger: 'blur',
    },
    {
      validator: (rule, value, callback) => {
        if (registerForm.value.password != registerForm.value.re_password) {
          callback(new Error(t('views.login.loginForm.re_password.validatorMessage')))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
  code: [  // 改为code以匹配后端API
    {
      required: true,
      message: t('views.login.loginForm.captcha.requiredMessage'),
      trigger: 'blur',
    },
  ],
})

const registerHandle = () => {
  console.log('开始注册流程...')
  console.log('注册表单数据:', registerForm.value)
  
  loading.value = true
  registerFormRef.value
    ?.validate()
    .then(() => {
      console.log('表单验证通过，准备调用注册API...')
      // 调用注册API
      return userApi.register(registerForm.value, loading)
    })
    .then((response) => {
      console.log('注册API调用成功:', response)
      MsgSuccess(t('views.login.registerSuccess'))
      router.push({ name: 'login' })
    })
    .catch((error) => {
      console.error('注册失败:', error)
      console.error('错误详情:', error.response?.data || error.message)
      MsgError(error.message || t('views.login.registerFailed'))
    })
    .finally(() => {
      loading.value = false
    })
}

function makeCode() {
  loginApi.getCaptcha().then((res: any) => {
    identifyCode.value = res.data.captcha
  })
}

onBeforeMount(() => {
  makeCode()
})

const newDefaultSlogan = computed(() => {
  const default_login = '强大易用的企业级智能体平台'
  if (!theme.themeInfo?.slogan || default_login == theme.themeInfo?.slogan) {
    return t('theme.defaultSlogan')
  } else {
    return theme.themeInfo?.slogan
  }
})

onMounted(() => {
  makeCode()
})
</script>

<style lang="scss" scoped>
.register-form {
  .input-item {
    width: 100%;
  }
}

.operate-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style> 