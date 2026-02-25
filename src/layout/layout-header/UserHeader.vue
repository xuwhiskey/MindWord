<template>
  <div class="gemini-header flex-center">
    <div class="logo-area">
      <LogoFull />
    </div>

    <div class="flex-between w-full">
      <div class="ml-16 flex align-center">
        <div class="header-divider mr-16" v-if="hasPermission(EditionConst.IS_EE, 'OR')"></div>
        <WorkspaceDropdown
          v-if="hasPermission(EditionConst.IS_EE, 'OR')"
          :data="user.workspace_list"
          :currentWorkspace="currentWorkspace"
          @changeWorkspace="changeWorkspace"
        />
        <TopMenu class="ml-8"></TopMenu>
      </div>
      
      <div class="right-actions flex align-center">
        <TopAbout class="mr-12"></TopAbout>
        <Avatar></Avatar>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
// ... (Script 保持不变)
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import TopMenu from './top-menu/index.vue'
import Avatar from './avatar/index.vue'
import TopAbout from './top-about/index.vue'
import { EditionConst } from '@/utils/permission/data'
import { hasPermission } from '@/utils/permission/index'
import type { WorkspaceItem } from '@/api/type/workspace'
import useStore from '@/stores'
const router = useRouter()
const route = useRoute()
const { user } = useStore()
const currentWorkspace = computed(() => { const currentId = user.getWorkspaceId(); return user.workspace_list.find((w) => String(w.id) === String(currentId)) })
function changeWorkspace(item: WorkspaceItem) {
  const { meta: { activeMenu } } = route as any
  if (String(item.id) === String(user.getWorkspaceId())) return
  user.setWorkspaceId(item.id)
  if (activeMenu?.includes('application') && route.path !== '/application') { router.push('/application') } else if (activeMenu?.includes('knowledge') && route.path !== '/knowledge') { router.push('/knowledge') } else if (activeMenu?.includes('tool') && route.path !== '/tool') { router.push('/tool') } else { window.location.reload() }
}
</script>

<style lang="scss" scoped>
.gemini-header {
  height: 64px;
  box-sizing: border-box;
  padding: 0 24px;
  background: #fff;
  /* 移除边框，保持通透感 */
}

.header-divider {
  width: 1px;
  height: 24px;
  background-color: #e0e3e7;
}
</style>