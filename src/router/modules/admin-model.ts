import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'

const AdminModelRouter = {
  path: '/admin/model',
  name: 'admin-model',
  meta: {
    title: '模型管理',
    menu: true,
    permission: [
      RoleConst.USER.getWorkspaceRole,
      RoleConst.WORKSPACE_MANAGE.getWorkspaceRole,
      PermissionConst.MODEL_READ.getWorkspacePermission,
      PermissionConst.MODEL_READ.getWorkspacePermissionWorkspaceManageRole,
    ],
    meta: { activeMenu: '/admin/model' },
    group: 'workspace',
    order: 5,
  },
  redirect: '/admin/model',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'admin-model-index',
      meta: {
        title: '模型主页',
        activeMenu: '/admin/model',
        sameRoute: 'admin-model',
      },
      component: () => import('@/views/model/index.vue'),
    },
  ],
}

export default AdminModelRouter 