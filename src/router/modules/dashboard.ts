import { RoleConst } from '@/utils/permission/data'

const dashboardRouter = {
  path: '/dashboard',
  name: 'dashboard',
  meta: {
    title: '主控制台',
    menu: true,
    permission: [RoleConst.USER.getWorkspaceRole],
    group: 'workspace',
    order: 0,
    icon: 'app-dashboard',
  },
  redirect: '/dashboard',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'dashboard-index',
      meta: { 
        title: '主控制台', 
        activeMenu: '/dashboard', 
        sameRoute: 'dashboard'
      },
      component: () => import('@/views/dashboard/index.vue'),
    },
  ],
}

export default dashboardRouter 