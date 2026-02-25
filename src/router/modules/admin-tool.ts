import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'

const AdminToolRouter = {
  path: '/admin/tool',
  name: 'admin-tool',
  meta: {
    title: '工具管理',
    menu: true,
    permission: [
      RoleConst.USER.getWorkspaceRole,
      RoleConst.WORKSPACE_MANAGE.getWorkspaceRole,
      PermissionConst.TOOL_READ.getWorkspacePermission,
      PermissionConst.TOOL_READ.getWorkspacePermissionWorkspaceManageRole,
    ],
    group: 'workspace',
    order: 4,
  },
  redirect: '/admin/tool',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'admin-tool-index',
      meta: { title: '工具主页', activeMenu: '/admin/tool', sameRoute: 'admin-tool' },
      component: () => import('@/views/tool/index.vue'),
    },
  ],
}

export default AdminToolRouter 