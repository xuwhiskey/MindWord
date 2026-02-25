<template>
  <div class="pdf-container">
    <embed v-if="isPdf" class="pdf-embed" :src="pdfSrc" type="application/pdf" />
    <div v-else class="empty-state">非 PDF 文件，无法预览</div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
const props = defineProps<{ detail?: any }>()

const isPdf = computed(() => props.detail?.meta?.source_file_id)
const pdfSrc = computed(() => {
  const fileId = props.detail?.meta?.source_file_id
  const prefix = (window as any).MindWord?.prefix || ''
  return fileId ? `${prefix}/oss/file/${fileId}` : ''
})
</script>

<style scoped>
.pdf-container { width: 100%; height: 70vh; min-height: 500px; background: #f8f9fa; display: flex; align-items: center; justify-content: center; border-radius: 12px; overflow: hidden; }
.pdf-embed { width: 100%; height: 100%; border: none; }
.empty-state { color: #9aa0a6; }
</style>