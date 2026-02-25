import {defineStore} from 'pinia'
import * as ChatAPI from '@/api/chat/chat'
import type {ChatProfile, ChatUserProfile} from '@/api/type/chat'
import type {LoginRequest} from '@/api/type/user'
import type {Ref} from 'vue'
import {getBrowserLang} from '@/locales/index'
import * as LoginApi from "@/api/user/login.ts";
import useUserStore from "@/stores/modules/user.ts";

interface ChatUser {
  // 用户id
  id: string
}

export interface ChatState {
  chat_profile?: ChatProfile
  application?: any
  chatUserProfile?: ChatUserProfile
  token?: string
  accessToken?: string
}

const useChatUserStore = defineStore('chat-user', {
  state: (): ChatState => ({
    chat_profile: undefined,
    application: undefined,
    accessToken: undefined,
  }),
  actions: {
    getLanguage() {
      return localStorage.getItem(`${this.accessToken}-locale`) || getBrowserLang()
    },
    setAccessToken(accessToken: string) {
      this.accessToken = accessToken
    },
    getChatProfile() {
      return ChatAPI.chatProfile(this.accessToken as string).then((ok: any) => {
        this.chat_profile = ok.data
        return this.chat_profile
      })
    },
    async getChatUserProfile() {
      const res = await ChatAPI.getChatUserProfile()
      this.chatUserProfile = res.data
    },
    applicationProfile() {
      return ChatAPI.applicationProfile().then((ok: any) => {
        if (ok && ok.data) {
          const data = ok.data
          // 若接口返回的是用户信息（无 model_id 等），则视为非应用配置，不覆盖
          const isApplication = data && (data.model_id != null || data.type != null || data.knowledge_setting != null)
          if (isApplication) {
            this.application = data
            localStorage.setItem(`${this.accessToken}-locale`, (data as any)?.language || this.getLanguage())
            const chatKey = `chat_app_${this.accessToken}`
            localStorage.setItem(chatKey, JSON.stringify(data))
            return data
          }
          throw new Error('应用信息为空')
        } else {
          throw new Error('应用信息为空')
        }
      }).catch((error: any) => {
        console.error('❌ 获取应用信息失败:', error)
        // 与「去对话」入口使用的 key 一致：chat_app_${accessToken}
        const chatKey = `chat_app_${this.accessToken}`
        const cachedApp = localStorage.getItem(chatKey)
        if (cachedApp) {
          try {
            this.application = JSON.parse(cachedApp)
            return this.application
          } catch (e) {
            console.error('❌ 解析缓存应用信息失败:', e)
          }
        }
        throw error
      })
    },
    isAuthentication() {
      if (this.chat_profile) {
        return Promise.resolve(this.chat_profile.authentication)
      } else {
        return this.getChatProfile().then((ok) => {
          return ok?.authentication
        })
      }
    },
    getToken() {
      if (this.token) {
        return this.token
      }
      const token = sessionStorage.getItem(`${this.accessToken}-accessToken`)
      if (token) {
        this.token = token
        return token
      }
      const local_token = localStorage.getItem(`${this.accessToken}-accessToken`)
      if (local_token) {
        this.token = local_token
        return local_token
      }
      return localStorage.getItem(`accessToken`)
    },
    setToken(token: string) {
      this.token = token
      sessionStorage.setItem(`${this.accessToken}-accessToken`, token)
      localStorage.setItem(`${this.accessToken}-accessToken`, token)
    },
    /**
     *匿名认证
     */
    anonymousAuthentication() {
      return ChatAPI.anonymousAuthentication(this.accessToken as string).then((ok: any) => {
        this.setToken(ok.data.token)
        return this.token
      })
    },
    passwordAuthentication(password: string) {
      return ChatAPI.passwordAuthentication(this.accessToken as string, password).then((ok: any) => {
        this.setToken(ok.data.token)
        return this.token
      })
    },
    login(request: LoginRequest, loading?: Ref<boolean>) {
      return ChatAPI.login(this.accessToken as string, request, loading).then((ok: any) => {
        this.setToken(ok.data.token)
        return this.token
      })
    },
    logout() {
      return ChatAPI.logout().then(() => {
        sessionStorage.removeItem(`${this.accessToken}-accessToken`)
        localStorage.removeItem(`${this.accessToken}-accessToken`)
        return true
      })
    },
    async getQrSource() {
      return Promise.resolve([])
    },
  },
})

export default useChatUserStore
