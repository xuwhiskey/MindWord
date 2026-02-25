<template>
  <div class="paragraph-list-container">
    <el-scrollbar height="60vh">
      <div class="p-16">
        <template v-if="list.length > 0">
          <ParagraphCard 
            v-for="(item, index) in list" 
            :key="index" 
            :data="item" 
            :content="item.content" 
            :index="index" 
          />
        </template>
        <div v-else class="text-center text-secondary py-16">
          {{ $t('chat.KnowledgeSource.noSource') }}
        </div>
      </div>
    </el-scrollbar>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import ParagraphCard from './ParagraphCard.vue'

const props = defineProps<{ detail?: any }>()

const list = computed(() => {
  const data = props.detail?.paragraph_list || props.detail?.references || []
  return Array.isArray(data) ? data : []
})
</script>

<style scoped>
.text-secondary { color: #757575; font-size: 14px; }
</style>