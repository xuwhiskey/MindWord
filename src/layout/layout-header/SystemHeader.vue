<template>
  <div class="gemini-header flex-center">
    <div class="logo mt-4">
      <LogoFull />
    </div>

    <div class="flex-between w-full align-center ml-16">
      <div class="flex align-center">
        <div class="header-divider"></div>
        <h4 class="header-title">{{ $t('views.system.title') }}</h4>
      </div>
      
      <div class="flex align-center mr-8">
        <TopAbout></TopAbout>
        <div class="header-divider mx-8"></div>
        <el-button class="gemini-text-btn" link @click="router.push({ path: '/' })"
          v-if="hasPermission([RoleConst.USER.getWorkspaceRole,RoleConst.EXTENDS_USER.getWorkspaceRole, RoleConst.EXTENDS_WORKSPACE_MANAGE.getWorkspaceRole, RoleConst.WORKSPACE_MANAGE.getWorkspaceRole],'OR')"
        >
          <AppIcon class="mr-4" iconName="app-workspace" style="font-size: 16px"></AppIcon>
          {{ $t('views.workspace.toWorkspace') }}
        </el-button>
      </div>
    </div>
    <Avatar></Avatar>
  </div>
</template>

<script setup lang="ts">
// ...
import { RoleConst } from '@/utils/permission/data'
import Avatar from './avatar/index.vue'
import TopAbout from './top-about/index.vue'
import { useRouter } from 'vue-router'
import { hasPermission } from '@/utils/permission'
const router = useRouter()
</script>

<style lang="scss" scoped>
.gemini-header {
  height: 64px; /* 稍微增高 */
  box-sizing: border-box;
  padding: 0 24px;
  background: #fff;
  /* 移除边框，改用层级阴影可选，这里保持干净 */
}

.header-divider {
  width: 1px;
  height: 20px;
  background-color: #e0e3e7;
  margin: 0 16px;
}

.header-title {
  color: #1f1f1f;
  font-weight: 600;
  margin: 0;
}

.gemini-text-btn {
  font-weight: 500;
  &:hover {
    color: var(--el-color-primary);
    background-color: #f0f4f9; /* 添加背景色 Hover */
    border-radius: 8px;
  }
}
</style>