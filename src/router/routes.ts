import type { RouteRecordRaw } from 'vue-router'

const modules: any = import.meta.glob('./modules/*.ts', { eager: true })

const rolesRoutes: RouteRecordRaw[] = [
  ...Object.keys(modules).map((key) => modules[key].default),
]

export const routes: Array<RouteRecordRaw> = [
  {
    path: '/',
    name: 'home',
    redirect: '/dashboard',
    component: () => import('@/layout/layout-template/SimpleLayout.vue'),
    children: [
      ...rolesRoutes,
      {
        path: '/no-permission',
        name: 'noPermission',
        redirect: '/no-permission',
        meta: {},
        children: [
          {
            path: '/no-permission',
            name: 'noPermissionD',
            meta: {},
            component: () => import('@/views/error/NoPermission.vue'),
          },
        ],
        component: () => import('@/layout/layout-template/SimpleLayout.vue'),
      },
    ],
  },

  // 主控制台已移至 router/modules/dashboard.ts

  // 高级编排
  {
    path: '/application/:id/workflow',
    name: 'ApplicationWorkflow',
    meta: { activeMenu: '/application' },
    component: () => import('@/views/application-workflow/index.vue'),
  },
  // 管理后台高级编排
  {
    path: '/admin/application/:id/workflow',
    name: 'AdminApplicationWorkflow',
    meta: { activeMenu: '/admin/application' },
    component: () => import('@/views/application-workflow/index.vue'),
  },
  // 对话
  {
    path: '/chat/:accessToken',
    name: 'Chat',
    component: () => import('@/views/chat/index.vue'),
  },

  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/login/index.vue'),
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/login/Register.vue'),
  },
  {
    path: '/forgot_password',
    name: 'ForgotPassword',
    component: () => import('@/views/login/ForgotPassword.vue'),
  },
  {
    path: '/reset_password/:code/:email',
    name: 'ResetPassword',
    component: () => import('@/views/login/ResetPassword.vue'),
  },
  {
    path: '/no-service',
    name: 'NoService',
    component: () => import('@/views/error/NoService.vue'),
  },
  {
    path: '/:pathMatch(.*)',
    name: '404',
    component: () => import('@/views/error/404.vue'),
  },
]

// 添加一个函数，用于处理路由的权限元信息
export function processRoutePermissions(routes: RouteRecordRaw[]) {
  routes.forEach(route => {
    // 移除权限要求
    if (route.meta && route.meta.permission) {
      delete route.meta.permission
    }
    
    // 递归处理子路由
    if (route.children && route.children.length > 0) {
      processRoutePermissions(route.children)
    }
  })
}

// 处理所有路由的权限
processRoutePermissions(routes)
