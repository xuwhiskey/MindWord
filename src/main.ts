import '@/styles/index.scss'
import ElementPlus from 'element-plus'
import * as ElementPlusIcons from '@element-plus/icons-vue'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import enUs from 'element-plus/es/locale/lang/en'
import zhTW from 'element-plus/es/locale/lang/zh-tw'
import { createApp, nextTick } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from '@/router'
import i18n from '@/locales'
import Components from '@/components'
import directives from '@/directives'
import useStore from '@/stores'

import { config } from 'md-editor-v3'
import screenfull from 'screenfull'

import katex from 'katex'
import 'katex/dist/katex.min.css'

import Cropper from 'cropperjs'
import 'cropperjs/dist/cropper.css'

import mermaid from 'mermaid'

import highlight from 'highlight.js'
import 'highlight.js/styles/atom-one-dark.css'

config({
  editorExtensions: {
    highlight: {
      instance: highlight,
    },
    screenfull: {
      instance: screenfull,
    },
    katex: {
      instance: katex,
    },
    cropper: {
      instance: Cropper,
    },
    mermaid: {
      instance: mermaid,
    },
  },
})
const app = createApp(App)
app.use(createPinia())

// 全局错误处理
// 修改 app.config.errorHandler
app.config.errorHandler = (err: any, vm, info) => {
  console.log('全局错误:', err)
  console.log('错误信息:', info)
  console.log('组件实例:', vm)
  
  if (typeof err === 'object' && err !== null && 'message' in err && 
      typeof err.message === 'string' && err.message.includes('getBoundingClientRect')) {
    console.log('检测到Element Plus DOM操作错误，使用 nextTick 重试')
    nextTick(() => {
      // 重试逻辑，例如重新渲染组件
      if (vm?.$forceUpdate) vm.$forceUpdate()
    })
  }
}

// 初始化用户信息
const { user } = useStore()
user.initUserInfo()

for (const [key, component] of Object.entries(ElementPlusIcons)) {
  app.component(key, component)
}
const locale_map: any = {
  'zh-CN': zhCn,
  'zh-Hant': zhTW,
  'en-US': enUs,
}
app.use(ElementPlus, {
  locale: locale_map[localStorage.getItem('MindWord-locale') || navigator.language || 'en-US'],
})
app.use(directives)
app.use(router)
app.use(i18n)
app.use(Components)
app.mount('#app')
