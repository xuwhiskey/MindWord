import {defineStore} from 'pinia'
import {type Ref} from 'vue'
import type {User} from '@/api/type/user'
import * as UserApi from '@/api/user/user'
import WorkspaceApi from '@/api/workspace/workspace'
import {useLocalStorage} from '@vueuse/core'
import {get} from '@/request/index'

import {localeConfigKey, getBrowserLang} from '@/locales/index'
import useThemeStore from './theme'
import {defaultPlatformSetting} from '@/utils/theme'
import useLoginStore from './login'

export interface userStateTypes {
  userInfo: User | null
  version?: string
  license_is_valid: boolean
  edition: 'CE' | 'PE' | 'EE'
  workspace_id: string
  workspace_list: Array<any>
}

const useUserStore = defineStore('user', {
  state: (): userStateTypes => ({
    userInfo: null,
    version: '',
    license_is_valid: false,
    edition: 'CE',
    workspace_id: '',
    workspace_list: [],
  }),
  actions: {
    // 初始化用户信息
    initUserInfo() {
      try {
        const savedUserInfo = localStorage.getItem('userInfo')
        if (savedUserInfo) {
          this.userInfo = JSON.parse(savedUserInfo)
        }
      } catch (error) {
        console.error('Failed to restore user info from localStorage:', error)
      }
    },
    getLanguage() {
      return localStorage.getItem('MindWord-locale') || getBrowserLang()
    },
    setWorkspaceId(workspace_id: string) {
      this.workspace_id = workspace_id
      localStorage.setItem('workspace_id', workspace_id)
    },
    getWorkspaceId(): string {
      const stored = this.workspace_id || localStorage.getItem('workspace_id') || ''
      const fallback = stored || 'default'
      if (fallback === 'default' && this.workspace_list?.length && !this.workspace_list.some((w: any) => w.id === 'default')) {
        return this.workspace_list[0].id
      }
      return fallback || 'default'
    },

    getPermissions() {
      const perms = [...(this.userInfo?.permissions || [])]
      if (this.edition === 'EE' && this.license_is_valid) {
        perms.push('X-PACK-EE')
      }
      return perms
    },

    getEdition() {
      if (this.edition === 'EE' && this.license_is_valid) {
        return 'X-PACK-EE'
      }
      return 'X-PACK-CE'
    },

    getRole() {
      if (this.userInfo) {
        return this.userInfo?.role || []
      } else {
        return []
      }
    },

    is_admin() {
      return this.userInfo?.role?.includes('ADMIN') || false
    },
    showXpack() {
      return this.edition != 'CE'
    },
    isEnterprise() {
      return this.edition != 'CE' && !this.license_is_valid
    },
    isExpire() {
      return this.edition != 'CE' && !this.license_is_valid
    },
    isCE() {
      return this.edition == 'CE' || !this.license_is_valid
    },
    isPE() {
      return this.edition == 'PE' && this.license_is_valid
    },
    isEE() {
      return this.edition === 'EE' && this.license_is_valid
    },
    getHasPermissionWorkspaceManage() {
      const workspaceManagePermissions = this.userInfo?.role
        .filter((permission) => permission.startsWith('WORKSPACE_MANAGE'))
        .map((permission) => {
          return permission
        })
      return workspaceManagePermissions || []
    },
    getEditionName() {
      return this.edition
    },
    async fetchSystemProfile() {
      try {
        const res = await get('/system/profile')
        if (res?.data) {
          this.edition = res.data.edition || 'CE'
          this.license_is_valid = res.data.license_is_valid || false
          this.version = res.data.version || ''
        }
      } catch (e) {
        console.warn('Failed to fetch system profile:', e)
      }
    },
    async profile(loading?: Ref<boolean>) {
      try {
        // 先获取系统版本信息
        await this.fetchSystemProfile()

        const res = await UserApi.getUserProfile(loading)
        this.userInfo = res.data
        // 保存用户信息到localStorage
        localStorage.setItem('userInfo', JSON.stringify(res.data))
        // 拉取用户可访问的工作空间列表，并确保当前 workspace_id 为可访问的（新用户无 default 时切到个人工作空间）
        try {
          const wsRes = await WorkspaceApi.getWorkspaceListByUser(loading)
          const list = wsRes?.data || []
          this.workspace_list = list
          const currentId = this.workspace_id || localStorage.getItem('workspace_id') || 'default'
          const inList = list.some((w: any) => w.id === currentId)
          if (list.length > 0 && (currentId === 'default' || !inList)) {
            this.setWorkspaceId(list[0].id ?? 'default')
          }
        } catch (e) {
          console.warn('Failed to load workspace list:', e)
        }
        return res.data
      } catch (error) {
        console.error('Failed to get user profile:', error)
        throw error
      }
    },
    async asyncGetProfile() {
      try {
        await this.fetchSystemProfile()

        const res = await UserApi.getUserProfile()
        this.userInfo = res.data
        localStorage.setItem('userInfo', JSON.stringify(res.data))
        try {
          const wsRes = await WorkspaceApi.getWorkspaceListByUser()
          const list = wsRes?.data || []
          this.workspace_list = list
          const currentId = this.workspace_id || localStorage.getItem('workspace_id') || 'default'
          const inList = list.some((w: any) => w.id === currentId)
          if (list.length > 0 && (currentId === 'default' || !inList)) {
            this.setWorkspaceId(list[0].id ?? 'default')
          }
        } catch (_) {}
        return res.data
      } catch (error) {
        console.error('Failed to get user profile:', error)
        throw error
      }
    },
    async postUserLanguage(lang: string, _loading?: Ref<boolean>) {
      this.userInfo = { ...this.userInfo, language: lang } as any
      return this.userInfo
    },
    /** 仅刷新工作区列表（下拉打开时或编辑工作空间后调用）。若当前工作空间已不在列表中（如被禁用），自动切到第一个可用。 */
    async refreshWorkspaceList(loading?: Ref<boolean>) {
      try {
        const wsRes = await WorkspaceApi.getWorkspaceListByUser(loading)
        const list = wsRes?.data || []
        this.workspace_list = list
        const currentId = this.workspace_id || localStorage.getItem('workspace_id') || 'default'
        const inList = list.some((w: any) => String(w.id) === String(currentId))
        if (list.length > 0 && !inList) {
          this.setWorkspaceId(list[0].id ?? 'default')
        }
      } catch (_) {}
    },
  },
})

export default useUserStore
