import { PermissionConst, EditionConst, RoleConst } from '@/utils/permission/data'

const AdminKnowledgeRouter = {
  path: '/admin/knowledge',
  name: 'admin-knowledge',
  meta: {
    title: '知识库管理',
    menu: true,
    permission: [RoleConst.USER.getWorkspaceRole],
    group: 'workspace',
    meta: { activeMenu: '/admin/knowledge' },
    order: 3,
  },
  redirect: '/admin/knowledge',
  component: () => import('@/layout/layout-template/SimpleLayout.vue'),
  children: [
    {
      path: '',
      name: 'admin-knowledge-index',
      meta: { title: '知识库主页', activeMenu: '/admin/knowledge', sameRoute: 'admin-knowledge' },
      component: () => import('@/views/knowledge/index.vue'),
    },
    
    // 知识库详情页面
    {
      path: ':knowledgeId/:folderId/document',
      name: 'admin-knowledge-document',
      meta: { title: '知识库文档', activeMenu: '/admin/knowledge' },
      component: () => import('@/views/document/index.vue'),
      hidden: true,
    },

    // 上传文档
    {
      path: 'document/upload/:folderId',
      name: 'admin-UploadDocument',
      meta: { activeMenu: '/admin/knowledge' },
      component: () => import('@/views/document/UploadDocument.vue'),
      hidden: true,
    },
    {
      path: 'import/:folderId',
      name: 'admin-ImportLarkDocument',
      meta: { activeMenu: '/admin/knowledge' },
      component: () => import('@/views/document/ImportLarkDocument.vue'),
      hidden: true,
    },
  ],
}

export default AdminKnowledgeRouter 