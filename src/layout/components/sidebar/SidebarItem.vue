<template>
  <div v-if="(!menu.meta || !menu.meta.hidden) && showMenu()" class="gemini-sidebar-item-container">
    <el-sub-menu
      v-if="menu?.children && menu?.children.length > 0"
      :index="menu.path"
      popper-class="sidebar-container-popper"
    >
      <template #title>
        <el-icon class="menu-icon-wrapper">
          <AppIcon v-if="menu.meta && menu.meta.icon" :iconName="menuIcon" class="sidebar-icon" />
        </el-icon>
        <span class="menu-title">{{ $t(menu.meta?.title as string) }}</span>
      </template>
      <sidebar-item
        v-hasPermission="child.meta?.permission"
        v-for="(child, index) in menu?.children"
        :key="index"
        :menu="child"
        :activeMenu="activeMenu"
      >
      </sidebar-item>
    </el-sub-menu>
    
    <el-menu-item
      v-else
      ref="subMenu"
      :index="menu.path"
      class="gemini-menu-item"
      popper-class="sidebar-popper"
      @click="clickHandle(menu)"
    >
      <!-- el-menu-item 使用默认插槽渲染内容；放到 #title 会导致内容不显示而留下空白占位 -->
      <el-icon class="menu-icon-wrapper">
        <AppIcon v-if="menu.meta && menu.meta.icon" :iconName="menuIcon" class="sidebar-icon" />
      </el-icon>
      <span class="menu-title" v-if="menu.meta && menu.meta.title">{{ $t(menu.meta?.title as string) }}</span>
    </el-menu-item>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter, useRoute, type RouteRecordRaw } from 'vue-router'
import { isWorkFlow } from '@/utils/application'

const props = defineProps<{
  menu: RouteRecordRaw
  activeMenu: any
}>()

const router = useRouter()
const route = useRoute()
// REMOVED: const { params: { id, type } } = route as any

function showMenu() {
  // FIX: Access route.params directly for reactivity
  const type = route.params.type
  if (isWorkFlow(type)) {
    return props.menu.name !== 'AppHitTest'
  } else {
    return true
  }
}

function clickHandle(item?: any) {
  // FIX: Access route.params directly
  const type = route.params.type
  const id = route.params.id
  if (isWorkFlow(type) && item?.name === 'AppSettingInfo') {
    router.push({ path: `/application/${id}/workflow` })
  }
}

const menuIcon = computed(() => {
  if (props.activeMenu === props.menu.path) {
    return props.menu.meta?.iconActive || props.menu?.meta?.icon
  } else {
    return props.menu?.meta?.icon
  }
})
</script>

<style scoped lang="scss">
.gemini-sidebar-item-container {
  margin-bottom: 4px;

  .sidebar-icon {
    font-size: 20px;
  }
  
  .menu-icon-wrapper {
    margin-right: 12px;
  }

  /* Capsule Menu Style */
  :deep(.el-menu-item), :deep(.el-sub-menu__title) {
    height: 44px;
    line-height: 44px;
    margin: 0 4px; 
    border-radius: 22px; 
    color: #444746;
    padding: 0 16px !important;
    transition: background-color 0.2s;

    &:hover {
      background-color: #f0f4f9 !important;
      color: #1f1f1f;
    }
  }

  /* Active State */
  :deep(.el-menu-item.is-active) {
    background-color: #c2e7ff !important;
    color: #001d35;
    font-weight: 600;
  }

  .el-sub-menu {
    :deep(.el-menu-item) {
      padding-left: 48px !important;
    }
  }
}
</style>