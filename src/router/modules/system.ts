import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'
import { ComplexPermission } from '@/utils/permission/type'

const systemRouter = {
  path: '/system',
  name: 'system',
  meta: { title: 'views.system.title' },
  hidden: true,
  redirect: '/system/user', // 添加默认重定向到用户管理
  component: () => import('@/layout/layout-template/SystemMainLayout.vue'),
  children: [
    {
      path: '/system/user',
      name: 'user',
      meta: {
        icon: 'User',
        iconActive: 'UserFilled',
        title: 'views.userManage.title',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'user',
        permission: [RoleConst.ADMIN, PermissionConst.USER_READ],
      },
      component: () => import('@/views/system/user-manage/index.vue'),
    },
    {
      path: '/system/workspace',
      name: 'workspace',
      meta: {
        icon: 'Setting',
        iconActive: 'Setting',
        title: 'views.workspace.title',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'workspace',
        permission: [RoleConst.ADMIN, PermissionConst.WORKSPACE_READ],
      },
      component: () => import('@/views/system/workspace/index.vue'),
    },
    {
      path: '/system/role',
      name: 'role',
      meta: {
        icon: 'Key',
        iconActive: 'Key',
        title: 'views.role.title',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'role',
        permission: [RoleConst.ADMIN, PermissionConst.ROLE_READ],
      },
      component: () => import('@/views/system/role/index.vue'),
    },
    {
      path: '/system/resource-management',
      name: 'resource-management',
      meta: {
        icon: 'Document',
        iconActive: 'Document',
        title: 'views.resourceManagement.title',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'resource-management',
        permission: [RoleConst.ADMIN],
      },
      component: () => import('@/views/system/resource-management/index.vue'),
    },
    {
      path: '/system/database-operations',
      name: 'database-operations',
      meta: {
        icon: 'Operation',
        iconActive: 'Operation',
        title: '数据库操作',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'database-operations',
        permission: [RoleConst.ADMIN],
      },
      component: () => import('@/views/system/database-operations/index.vue'),
    },
    {
      path: '/system/operate-log',
      name: 'operate-log',
      meta: {
        icon: 'Monitor',
        iconActive: 'Monitor',
        title: 'views.operateLog.title',
        activeMenu: '/system',
        parentPath: '/system',
        parentName: 'system',
        sameRoute: 'operate-log',
        permission: [RoleConst.ADMIN],
      },
      component: () => import('@/views/system/operate-log/index.vue'),
    },
  ],
}

export default systemRouter
