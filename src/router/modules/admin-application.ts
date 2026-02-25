import { PermissionConst, RoleConst } from '@/utils/permission/data'

const adminApplicationRouter = {
  path: '/admin/application',
  name: 'admin-application',
  meta: {
    title: '应用管理',
    menu: true,
    permission: [
      RoleConst.USER.getWorkspaceRole,
      RoleConst.WORKSPACE_MANAGE.getWorkspaceRole,
      PermissionConst.APPLICATION_READ.getWorkspacePermissionWorkspaceManageRole,
      PermissionConst.APPLICATION_READ.getWorkspacePermission,
    ],
    group: 'workspace',
    order: 2,
  },
  redirect: '/admin/application',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'admin-application-index',
      meta: { title: '应用主页', activeMenu: '/admin/application', sameRoute: 'admin-application' },
      component: () => import('@/views/application/index.vue'),
      hidden: true,
    },
  ],
}

export default adminApplicationRouter 