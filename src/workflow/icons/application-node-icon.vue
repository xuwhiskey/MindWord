<template>
  <el-avatar
    v-if="item && isAppIcon(item.icon)"
    shape="square"
    :size="size || 32"
    style="background: none"
    class="mr-8"
  >
    <img :src="item.icon" alt="" />
  </el-avatar>
  <LogoIcon v-else :height="(size || 32) + 'px'" />
</template>
<script setup lang="ts">
import { isAppIcon } from '@/utils/common'
defineProps<{
  item?: {
    name?: string
    icon?: string
  } | null
  size?: number
}>()
</script>
