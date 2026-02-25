import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'

const KnowledgeRouter = {
  path: '/knowledge',
  name: 'knowledge',
  meta: {
    title: 'views.knowledge.title',
    menu: false, // 隐藏菜单，避免与管理后台路由重复
    // 简化权限配置，确保可以正常访问
    permission: [RoleConst.USER.getWorkspaceRole],
    group: 'workspace',
    meta: { activeMenu: '/knowledge' },
    order: 2,
  },
  redirect: '/knowledge',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'knowledge-index',
      meta: { title: '知识库主页', activeMenu: '/knowledge', sameRoute: 'knowledge' },
      component: () => import('@/views/knowledge/index.vue'),
    },
    
    // 知识库详情页面
    {
      path: ':knowledgeId/:folderId/document',
      name: 'knowledge-document',
      meta: { title: '知识库文档', activeMenu: '/knowledge' },
      component: () => import('@/views/document/index.vue'),
      hidden: true,
    },

    // 上传文档
    {
      path: 'document/upload/:folderId',
      name: 'UploadDocument',
      meta: { activeMenu: '/knowledge' },
      component: () => import('@/views/document/UploadDocument.vue'),
      hidden: true,
    },
    {
      path: 'import/:folderId',
      name: 'ImportLarkDocument',
      meta: { activeMenu: '/knowledge' },
      component: () => import('@/views/document/ImportLarkDocument.vue'),
      hidden: true,
    },
    // 召回测试
    {
      path: ':knowledgeId/:folderId/hit-test',
      name: 'KnowledgeHitTest',
      meta: { activeMenu: '/knowledge' },
      component: () => import('@/views/hit-test/index.vue'),
      hidden: true,
    },
  ],
}

export default KnowledgeRouter
