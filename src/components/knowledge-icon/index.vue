<template>
  <el-avatar shape="square" :size="32" :style="{ background: getBackgroundColor() }">
    <img v-if="type === 1" src="@/assets/knowledge/icon_kb_web.svg" style="width: 58%" alt="" />
    <img v-else src="@/assets/knowledge/icon_kb_doc.svg" style="width: 58%" alt="" />
  </el-avatar>
</template>

<script setup lang="ts">
interface Props {
  type: number
}

const props = defineProps<Props>()

const getBackgroundColor = () => {
  if (props.type === 1) {
    return '#7f3bf5' // 网页知识库 - 紫色背景
  } else {
    return '#3370ff' // 通用知识库 - 蓝色背景
  }
}
</script>

<style lang="scss" scoped></style> 