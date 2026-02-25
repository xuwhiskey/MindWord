<template>
  <div class="top-menu-container flex align-center h-full flex-nowrap">
    <MenuItem
      :menu="menu"
      v-hasPermission="menu.meta?.permission"
      v-for="(menu, index) in topMenuList"
      :key="menu.path || index"
    >
    </MenuItem>
  </div>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { getChildRouteListByPathAndName } from '@/router/index'
import { hasPermission } from '@/utils/permission/index'
import MenuItem from './MenuItem.vue'

const topMenuList = computed(() => {
  const rawMenu = getChildRouteListByPathAndName('/', 'home')
  // 过滤权限
  let menu = rawMenu.filter(
    (item) =>
      item.meta?.menu &&
      (item.meta.permission ? hasPermission(item.meta.permission as any, 'OR') : true),
  )
  // 排序
  menu.sort(
    (a, b) =>
      (a.meta ? (a.meta.order ? (a.meta.order as number) : 1) : 1) -
      (b.meta ? (b.meta.order ? (b.meta.order as number) : 1) : 1),
  )
  
  // 去重：防止因为路由配置问题导致出现两个相同的菜单
  const uniqueMenu = []
  const seenPaths = new Set()
  for (const item of menu) {
    if (item.path && !seenPaths.has(item.path)) {
       seenPaths.add(item.path)
       uniqueMenu.push(item)
    }
  }
  return uniqueMenu
})
</script>
<style lang="scss" scope>
.top-menu-container {
  height: 48px;
  /* 关键修复 */
  flex-wrap: nowrap;
  overflow: hidden; 
}
</style>