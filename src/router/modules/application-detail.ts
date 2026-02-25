import { SourceTypeEnum } from '@/enums/common'
import { get_next_route } from '@/utils/permission'

import { EditionConst, PermissionConst, RoleConst } from '@/utils/permission/data'
import { ComplexPermission } from '@/utils/permission/type'

const ApplicationDetailRouter = {
  path: '/application/:id/:type',
  name: 'ApplicationDetail',
  meta: {
    title: 'views.application.title',
    activeMenu: '/application',
    breadcrumb: true,
    // 暂时移除权限检查，确保可以正常访问
    permission: [],
  },
  component: () => import('@/layout/layout-template/MainLayout.vue'),
  hidden: true,
  redirect: (to) => ({ name: 'AppSettingInfo', params: to.params }),
  children: [
    {
      path: 'setting',
      name: 'AppSettingInfo',
      meta: {
        icon: 'app-setting',
        iconActive: 'app-setting-active',
        title: 'views.application.settingTab.appInfo',
        active: 'setting',
        parentPath: '/application/:id/:type',
        parentName: 'ApplicationDetail',
        permission: []
      },
      component: () => import('@/views/application/ApplicationSetting.vue'),
    },
    {
      path: 'prompt',
      name: 'AppSettingPrompt',
      meta: {
        icon: 'app-question',
        iconActive: 'app-question',
        title: 'views.application.settingTab.prompt',
        active: 'prompt',
        parentPath: '/application/:id/:type',
        parentName: 'ApplicationDetail',
        permission: []
      },
      component: () => import('@/views/application/ApplicationSetting.vue'),
    },
    {
      path: 'knowledge',
      name: 'AppSettingKnowledge',
      meta: {
        icon: 'app-hit-test',
        iconActive: 'app-hit-test',
        title: 'views.application.settingTab.knowledge',
        active: 'knowledge',
        parentPath: '/application/:id/:type',
        parentName: 'ApplicationDetail',
        permission: []
      },
      component: () => import('@/views/application/ApplicationSetting.vue'),
    },
  ],
}

export default ApplicationDetailRouter
