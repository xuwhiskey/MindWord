import { defineStore } from 'pinia'
import { cloneDeep } from 'lodash'
import { useElementPlusTheme } from 'use-element-plus-theme'
// import ThemeApi from '@/api/system-settings/theme' // API已删除
import type {Ref} from "vue";
export interface themeStateTypes {
  themeInfo: any
}
const defalueColor = '#3370FF'

const useThemeStore = defineStore('theme', {
  state: (): themeStateTypes => ({
    themeInfo: null,
  }),
  actions: {
    isDefaultTheme() {
      return !this.themeInfo?.theme || this.themeInfo?.theme === defalueColor
    },

    setTheme(data?: any) {
      const { changeTheme } = useElementPlusTheme(this.themeInfo?.theme || defalueColor)
      changeTheme(data?.['theme'] || defalueColor)
      this.themeInfo = cloneDeep(data)
    },

    async theme(loading?: Ref<boolean>) {
      // ThemeApi 已删除，此方法不再可用
      // return await ThemeApi.getThemeInfo(loading).then((ok) => {
      //   this.setTheme(ok.data)
      // })
      return Promise.resolve()
    },
  },
})

export default useThemeStore
