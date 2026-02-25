<template>
  <div class="gemini-login-layout">
    <div class="lang-switch" v-if="lang">
      <el-dropdown trigger="click" type="primary">
        <el-button round class="lang-btn">
          {{ currentLanguage }}
          <el-icon class="el-icon--right"><arrow-down /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu class="gemini-dropdown">
            <el-dropdown-item
              v-for="(lang, index) in langList"
              :key="index"
              :value="lang.value"
              @click="changeLang(lang.value)"
              class="flex-between"
            >
              <span :class="lang.value === user.getLanguage() ? 'primary-text' : ''">{{ lang.label }}</span>
              <el-icon v-if="lang.value === user.getLanguage()" class="primary-text"><Check /></el-icon>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <div class="login-center-content">
      <slot></slot>
    </div>

    <div class="login-footer"></div>
  </div>
</template>

<script setup lang="ts">
// ... (Script 逻辑保持不变)
import { computed } from 'vue'
import { getThemeImg } from '@/utils/theme'
import useStore from '@/stores'
import { useLocalStorage } from '@vueuse/core'
import { langList, localeConfigKey, getBrowserLang } from '@/locales/index'
defineProps({ lang: { type: Boolean, default: true } })
const { user, theme } = useStore()
const changeLang = (lang: string) => { useLocalStorage(localeConfigKey, getBrowserLang()).value = lang; window.location.reload() }
const currentLanguage = computed(() => { return langList.value?.filter((v: any) => v.value === user.getLanguage())?.[0]?.label })
</script>

<style lang="scss" scoped>
.gemini-login-layout {
  height: 100vh;
  width: 100vw;
  background-color: #f0f4f9; /* Gemini 浅蓝灰背景 */
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  position: relative;
}

.lang-switch {
  position: absolute;
  top: 24px;
  right: 24px;
  
  .lang-btn {
    background: transparent;
    border: none;
    color: #444746;
    &:hover {
      background-color: rgba(0,0,0,0.05);
    }
  }
}

.login-center-content {
  z-index: 1;
  width: 100%;
  display: flex;
  justify-content: center;
}

.primary-text {
  color: var(--el-color-primary);
  font-weight: 600;
}
</style>