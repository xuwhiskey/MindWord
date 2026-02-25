<template>
  <div
    class="gemini-menu-item-pill"
    :class="isActive ? 'active' : ''"
    @click="clickMenu"
  >
    <span class="title">{{ getMenuTitle(menu) }}</span>
  </div>
</template>

<script setup lang="ts">
import { useRouter, useRoute, type RouteRecordRaw } from 'vue-router'
import { computed } from 'vue'
const router = useRouter()
const route = useRoute()

const props = defineProps<{
  menu: RouteRecordRaw
}>()

const isActive = computed(() => {
  const { name, path, meta } = route
  // 增强激活判断：匹配 name 或 path，或者当前路径以菜单路径开头（处理子路由激活）
  return (name == props.menu.name) || 
         (path == props.menu.path) || 
         (meta?.activeMenu == props.menu.path) ||
         (path.startsWith(props.menu.path) && props.menu.path !== '/')
})

// 修复跳转逻辑
const clickMenu = () => {
  // 优先使用 path 跳转，这解决了"点击一直在加载"的问题
  if (props.menu.path) {
    router.push(props.menu.path)
  } else if (props.menu.name) {
    router.push({ name: props.menu.name })
  }
}

const getMenuTitle = (menu: RouteRecordRaw) => {
  const title = menu.meta?.title as string
  if (!title) return menu.name || '菜单'
  switch (menu.name) {
    case 'dashboard': return '主控制台'
    case 'application': return '应用'
    case 'knowledge': return '知识库'
    case 'tool': return '工具'
    case 'model': return '模型'
    default: return title
  }
}
</script>

<style lang="scss" scoped>
/* 保持 Gemini 胶囊风格 */
.gemini-menu-item-pill {
  margin-right: 8px;
  cursor: pointer;
  font-size: 15px;
  font-weight: 500;
  color: #444746;
  padding: 8px 16px;
  border-radius: 20px;
  transition: all 0.2s;
  /* 防止文字换行挤压 */
  white-space: nowrap;

  &:hover {
    background-color: #f0f4f9;
    color: #1f1f1f;
  }

  &.active {
    background-color: #e8f0fe;
    color: #1a73e8;
    font-weight: 600;
  }
}
</style>