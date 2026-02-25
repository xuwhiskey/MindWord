import { defineStore } from 'pinia'
import { type Ref } from 'vue'
import * as LoginApi from '@/api/user/login'
import type { LoginRequest } from '@/api/type/login'
import useUserStore from './user'

const useLoginStore = defineStore('login', {
  state: () => ({
    token: '',
  }),
  actions: {
    getToken(): string | null {
      if (this.token) {
        return this.token
      }
      return localStorage.getItem('token')
    },

    async asyncLogin(data: LoginRequest, loading?: Ref<boolean>) {
      return LoginApi.login(data).then(async (ok) => {
        this.token = ok?.data?.token
        localStorage.setItem('token', ok?.data?.token)
        const user = useUserStore()
        // 始终调用 profile()：拉取用户信息 + 工作区列表，并设置当前工作区为可访问的第一个（新用户默认个人工作区）
        return user.profile(loading)
      })
    },
    async logout() {
      return LoginApi.logout().then(() => {
        localStorage.removeItem('token')
        return true
      })
    },
    async getQrSource() {
      return Promise.resolve([])
    },
  },
})

export default useLoginStore
