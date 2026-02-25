<script setup lang="ts">
import { computed } from 'vue'
import Sidebar from '@/layout/components/sidebar/index.vue'
import AppMain from '@/layout/app-main/index.vue'
import useStore from '@/stores'
import { useRoute } from 'vue-router'

const route = useRoute()
// 只需要 user store 来处理过期逻辑
const { user } = useStore()

// 修复路由参数响应式问题
const isShared = computed(() => {
  const folderId = route.params.folderId
  const type = route.query.type
  return folderId === 'shared' || type === 'systemShare' || type === 'systemManage'
})
</script>

<template>
  <div class="gemini-layout-container">
    
    <div class="layout-body" :class="{ 'expire-padding': user.isExpire() }">
      
      <div class="layout-sidebar" v-if="!isShared">
        <Sidebar />
      </div>

      <div class="layout-content">
        <AppMain />
      </div>
    </div>
  </div>
</template>

<style lang="scss">
@use './index.scss';

.gemini-layout-container {
  background-color: #f0f4f9;
  width: 100vw;
  height: 100vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.layout-body {
  flex: 1;
  display: flex;
  flex-direction: row;
  overflow: hidden;
  position: relative;
  width: 100%;
  height: 100%;
}

.layout-sidebar {
  width: 260px;
  height: 100%;
  flex-shrink: 0;
  overflow-y: auto;
  border-right: 1px solid rgba(0,0,0,0.05);
  background-color: transparent;
  
  &::-webkit-scrollbar {
    width: 0; height: 0;
  }
}

.layout-content {
  flex: 1;
  height: 100%;
  overflow: hidden;
  position: relative;
  display: flex;
  flex-direction: column;
}

.expire-padding {
  padding-top: 0;
}
</style>