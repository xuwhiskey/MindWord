<template>
  <component
    :applicationAvailable="applicationAvailable"
    :is="currentTemplate"
    :application_profile="chatUser.application"
    :type="'ai-chat'"
    :key="route.fullPath"
  />
</template>
<script setup lang="ts">
import { ref, computed, onBeforeMount } from 'vue'
import { useRoute } from 'vue-router'
import useStore from '@/stores'
import { useI18n } from 'vue-i18n'
const { locale } = useI18n({ useScope: 'global' })
const route = useRoute()
const { chatUser, common } = useStore()

const components: any = import.meta.glob('@/views/chat/**/index.vue', {
  eager: true,
})

const {
  query: { mode },
} = route as any

const currentTemplate = computed(() => {
  let modeName = ''
  if (chatUser.application) {
    if (!mode || mode === 'pc' || mode === 'embed') {
      modeName = common.isMobile() ? 'mobile' : 'pc'
    } else {
      modeName = mode
    }
  } else {
    modeName = 'no-service'
  }
  const name = `/src/views/chat/${modeName}/index.vue`
  return components[name]?.default
})

const applicationAvailable = ref<boolean>(true)

// 尝试恢复应用信息（与「去对话」入口缓存的 key 一致）
const restoreApplicationInfo = () => {
  const accessToken = route.params.accessToken as string
  if (accessToken) {
    chatUser.setAccessToken(accessToken)
    const chatKey = `chat_app_${accessToken}`
    const cachedApp = localStorage.getItem(chatKey)
    if (cachedApp) {
      try {
        const appData = JSON.parse(cachedApp)
        chatUser.application = appData
        return true
      } catch (e) {
        console.error('解析缓存应用信息失败:', e)
      }
    }
  }
  return false
}

onBeforeMount(() => {
  locale.value = chatUser.getLanguage()
  restoreApplicationInfo()
})
</script>

