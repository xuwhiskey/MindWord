<script setup lang="ts">
import { computed } from 'vue'
import UserHeader from '@/layout/layout-header/UserHeader.vue'
import SystemHeader from '@/layout/layout-header/SystemHeader.vue'
import AppMain from '@/layout/app-main/index.vue'
import useStore from '@/stores'
import { useRoute } from 'vue-router'
const route = useRoute()
const { theme, user } = useStore()
const isDefaultTheme = computed(() => { return theme.isDefaultTheme() })
const { params: { folderId }, query: { type } } = route as any
const isShared = computed(() => { return folderId === 'shared' || type === 'systemShare' || type === 'systemManage' })
</script>

<template>
  <div class="app-layout gemini-layout">
    <div class="app-header-wrapper" :class="!isDefaultTheme ? 'custom-header' : ''">
      <el-alert
        v-if="user.isExpire()"
        :title="$t('layout.isExpire')"
        type="warning"
        class="border-b"
        show-icon
        :closable="false"
      />
      <SystemHeader v-if="isShared"></SystemHeader>
      <UserHeader v-else />
    </div>
    <div class="app-main-wrapper" :class="user.isExpire() ? 'isExpire' : ''">
      <AppMain />
    </div>
  </div>
</template>

<style lang="scss">
@use './index.scss';

.gemini-layout {
  background-color: #f8f9fa;
  display: flex;
  flex-direction: column;
  height: 100vh;
}

.app-header-wrapper {
  background: #fff;
  z-index: 100;
  flex-shrink: 0; /* 防止头部被压缩 */
}

.app-main-wrapper {
  flex: 1;
  overflow: hidden;
  position: relative;
}

/* --- 关键修复：防止嵌套布局导致双重 Header --- */
/* 如果 SimpleLayout 被嵌套在另一个 SimpleLayout 中，隐藏内部的 Header */
.app-layout .app-layout .app-header-wrapper {
  display: none !important;
}
/* 同时也隐藏可能存在的旧版 header class */
.app-layout .app-layout .app-header {
  display: none !important;
}
</style>a'vav