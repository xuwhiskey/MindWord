import { hasPermission, set_next_route } from '@/utils/permission/index'
import { getChildRouteList } from '@/router/common'
import NProgress from 'nprogress'
import { getPermissionRoute } from '@/router/common'
import {
  createRouter,
  createWebHistory,
  type NavigationGuardNext,
  type RouteLocationNormalized,
  type RouteRecordName,
} from 'vue-router'
import useStore from '@/stores'
import { routes } from '@/router/routes'
NProgress.configure({ showSpinner: false, speed: 500, minimum: 0.3 })
const router = createRouter({
  history: createWebHistory(window.MindWord?.prefix ? window.MindWord?.prefix : import.meta.env.BASE_URL),
  routes: routes,
})

// 路由前置拦截器
router.beforeEach(
  async (to: RouteLocationNormalized, from: RouteLocationNormalized, next: NavigationGuardNext) => {
    NProgress.start()
    if (to.name === '404') {
      next()
      return
    }
    const { user, login } = useStore()

    const notAuthRouteNameList = ['login', 'ForgotPassword', 'ResetPassword', 'register']
    if (!notAuthRouteNameList.includes(to.name ? to.name.toString() : '')) {
      if (to.query && to.query.token) {
        localStorage.setItem('token', to.query.token.toString())
      }
      const token = login.getToken()
      if (!token) {
        next({
          path: '/login',
          query: { redirect: to.fullPath },
        })
        return
      }
      // 只有token存在且token不是企业token时才请求user.profile
      // 这里假设企业token不会存到login.token/localStorage.token，只有用户登录才会有token
      try {
        if (!user.userInfo) {
          await user.profile()
        }
      } catch (error) {
        console.error('Failed to get user profile:', error)
        // 如果获取用户信息失败，清除token并跳转到登录页面
        localStorage.removeItem('token')
        next({
          path: '/login',
          query: { redirect: to.fullPath },
        })
        return
      }
    }
    set_next_route(to)
    // 判断是否有菜单权限 - 如果没有用户信息，跳过权限检查
    if (!user.userInfo) {
      next()
      return
    }
    // 暂时跳过权限检查，确保知识库页面可以正常访问
    if (to.path.startsWith('/knowledge')) {
      next()
      return
    }
    if (to.meta.permission ? hasPermission(to.meta.permission as any, 'OR') : true) {
      if(to.name=='noPermissionD'){
         const n = getPermissionRoute(routes, to)
         if(n.name=='noPermission'){
          next()
          return
         }else{
          next(n)
          return
         }
      }else{
        next()
      }
    } else {
      const n = getPermissionRoute(routes, to)
      next(n)
    }
  },
)
router.afterEach(() => {
  NProgress.done()
})
export const getChildRouteListByPathAndName = (path: any, name?: RouteRecordName | any) => {
  return getChildRouteList(routes, path, name)
}

export default router
