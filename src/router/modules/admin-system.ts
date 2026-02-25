import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'
import { ComplexPermission } from '@/utils/permission/type'

const AdminSystemRouter = {
  path: '/admin/system',
  name: 'admin-system',
  meta: { title: '系统管理' },
  hidden: true,
  redirect: '/admin/system/user',
  component: () => import('@/layout/layout-template/SystemMainLayout.vue'),
  children: [
    {
      path: 'user',
      name: 'admin-user',
      meta: {
        icon: 'User',
        iconActive: 'UserFilled',
        title: '用户管理',
        activeMenu: '/admin/system',
        parentPath: '/admin/system',
        parentName: 'admin-system',
        sameRoute: 'admin-user',
        permission: [RoleConst.ADMIN, PermissionConst.USER_READ],
      },
      component: () => import('@/views/system/user-manage/index.vue'),
    },
    {
      path: 'workspace',
      name: 'admin-workspace',
      meta: {
        icon: 'Setting',
        iconActive: 'Setting',
        title: '工作空间管理',
        activeMenu: '/admin/system',
        parentPath: '/admin/system',
        parentName: 'admin-system',
        sameRoute: 'admin-workspace',
        permission: [RoleConst.ADMIN, PermissionConst.WORKSPACE_READ],
      },
      component: () => import('@/views/system/workspace/index.vue'),
    },
    {
      path: 'role',
      name: 'admin-role',
      meta: {
        icon: 'Key',
        iconActive: 'Key',
        title: '角色管理',
        activeMenu: '/admin/system',
        parentPath: '/admin/system',
        parentName: 'admin-system',
        sameRoute: 'admin-role',
        permission: [RoleConst.ADMIN, PermissionConst.ROLE_READ],
      },
      component: () => import('@/views/system/role/index.vue'),
    },
    {
      path: 'resource-management',
      name: 'admin-resource-management',
      meta: {
        icon: 'Document',
        iconActive: 'Document',
        title: '资源管理',
        activeMenu: '/admin/system',
        parentPath: '/admin/system',
        parentName: 'admin-system',
        sameRoute: 'admin-resource-management',
        permission: [RoleConst.ADMIN],
      },
      component: () => import('@/views/system/resource-management/index.vue'),
    },
  ],
}

export default AdminSystemRouter 