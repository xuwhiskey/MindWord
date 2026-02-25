<template>
  <section class="app-main-container">
    <router-view v-slot="{ Component }">
      <transition appear name="fade-transform" mode="out-in">
        <keep-alive :include="cachedViews">
          <component :is="Component" :key="route.path" />
        </keep-alive>
      </transition>
    </router-view>
  </section>
</template>

<script setup lang="ts">
import { ref, onBeforeUpdate } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const cachedViews: any = ref([])
onBeforeUpdate(() => {
  const { name } = route
  if (name && !cachedViews.value.includes(name)) {
    cachedViews.value.push(name)
  }
})
</script>

<style scoped lang="scss">
.app-main-container {
  /* Gemini 风格：主内容区域通常有独特的背景色或圆角处理 */
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background-color: var(--app-main-bg-color, #ffffff); 
}
</style>