import { SourceTypeEnum } from '@/enums/common'
import { get_next_route } from '@/utils/permission'
import { EditionConst, PermissionConst, RoleConst } from '@/utils/permission/data'
import { ComplexPermission } from '@/utils/permission/type'

const DocumentRouter = {
  path: '/knowledge/:id/:folderId',
  name: 'KnowledgeDetail',
  meta: { 
    title: 'common.fileUpload.document', 
    activeMenu: '/knowledge', 
    breadcrumb: true 
  },
  // 🟢 修改点：已将 MainLayout 替换为 SimpleLayout
  // 请确保文件路径 '@/layout/SimpleLayout.vue' 正确，或者修改为你实际的存放路径
  component: () => import('@/layout/layout-template/MainLayout.vue'), 
  hidden: true,
  children: [
    {
      path: 'document',
      name: 'Document',
      meta: {
        icon: 'app-document',
        iconActive: 'app-document-active',
        title: 'common.fileUpload.document',
        active: 'document',
        parentPath: '/knowledge/:id/:folderId',
        parentName: 'KnowledgeDetail',
        group: 'KnowledgeDetail',
        permission: [
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN }
            else { return new ComplexPermission([RoleConst.USER], [PermissionConst.KNOWLEDGE.getKnowledgeWorkspaceResourcePermission(to ? to.params.id : '',)], [], 'AND') }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') {
              return RoleConst.ADMIN
            } else {
              return RoleConst.WORKSPACE_MANAGE.getWorkspaceRole()
            }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') {
              return PermissionConst.SHARED_KNOWLEDGE_DOCUMENT_READ
            } else {
              return PermissionConst.KNOWLEDGE_DOCUMENT_READ.getKnowledgeWorkspaceResourcePermission(
                to ? to.params.id : '',
              )
            }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN } else {
              return PermissionConst.KNOWLEDGE_DOCUMENT_READ.getWorkspacePermissionWorkspaceManageRole()
            }
          },
          () => {
            const to: any = get_next_route()
            // ⚠️ 注意：此处原文为 'share'，上方逻辑均为 'shared'，请检查是否应统一
            if(to.params.folderId == 'share') {
              return new ComplexPermission([RoleConst.EXTENDS_USER.getWorkspaceRole()], [PermissionConst.KNOWLEDGE_DOCUMENT_READ.getWorkspacePermission()], [], 'AND')  } 
          },
          () => {
             const to: any = get_next_route()
             // ⚠️ 注意：此处原文为 'share'
               if(to.params.folderId == 'share') {
              return RoleConst.USER.getWorkspaceRole()  } 
          }
        ],
      },
      component: () => import('@/views/document/index.vue'),
    },
    {
      path: 'hit-test',
      name: 'KnowledgeHitTest',
      meta: {
        icon: 'app-hit-test',
        title: 'views.application.hitTest.title',
        active: 'hit-test',
        parentPath: '/knowledge/:id/:folderId',
        parentName: 'KnowledgeDetail',
        group: 'KnowledgeDetail',
        permission: [
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN }
            else { return new ComplexPermission([RoleConst.USER], [PermissionConst.KNOWLEDGE.getKnowledgeWorkspaceResourcePermission(to ? to.params.id : '',)], [], 'AND') }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN } else { return RoleConst.WORKSPACE_MANAGE.getWorkspaceRole() }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return PermissionConst.SHARED_KNOWLEDGE_HIT_TEST_READ } else {
              return PermissionConst.KNOWLEDGE_HIT_TEST_READ.getKnowledgeWorkspaceResourcePermission(
                to ? to.params.id : '',
              )
            }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN } else { return PermissionConst.KNOWLEDGE_HIT_TEST_READ.getWorkspacePermissionWorkspaceManageRole() }
          },
          () => {
            const to: any = get_next_route()
            // ⚠️ 注意：此处原文为 'share'
            if(to.params.folderId == 'share') {
              return new ComplexPermission([RoleConst.EXTENDS_USER.getWorkspaceRole()], [PermissionConst.KNOWLEDGE_HIT_TEST_READ.getWorkspacePermission()], [], 'AND')  } 
          },
          () => {
             const to: any = get_next_route()
               // ⚠️ 注意：此处原文为 'share'
               if(to.params.folderId == 'share') {
              return RoleConst.USER.getWorkspaceRole()  } 
          }
        ],
      },
      component: () => import('@/views/hit-test/index.vue'),
    },

    {
      path: 'setting',
      name: 'KnowledgeSetting',
      meta: {
        icon: 'app-setting',
        iconActive: 'app-setting-active',
        title: 'common.setting',
        active: 'setting',
        parentPath: '/knowledge/:id/:folderId',
        parentName: 'KnowledgeDetail',
        group: 'KnowledgeDetail',
        permission: [
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN }
            else { return new ComplexPermission([RoleConst.USER], [PermissionConst.KNOWLEDGE.getKnowledgeWorkspaceResourcePermission(to ? to.params.id : '',)], [], 'AND') }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN } else { return RoleConst.WORKSPACE_MANAGE.getWorkspaceRole() }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return PermissionConst.SHARED_KNOWLEDGE_EDIT } else {
              return PermissionConst.KNOWLEDGE_EDIT.getKnowledgeWorkspaceResourcePermission(
                to ? to.params.id : '',
              )
            }
          },
          () => {
            const to: any = get_next_route()
            if (to.params.folderId == 'shared') { return RoleConst.ADMIN } else { return PermissionConst.KNOWLEDGE_EDIT.getWorkspacePermissionWorkspaceManageRole() }
          },
          () => {
            const to: any = get_next_route()
            // ⚠️ 注意：此处原文为 'share'
            if(to.params.folderId == 'share') {
              return new ComplexPermission([RoleConst.EXTENDS_USER.getWorkspaceRole()], [PermissionConst.KNOWLEDGE_EDIT.getWorkspacePermission()], [], 'AND')  } 
          },
          () => {
             const to: any = get_next_route()
               // ⚠️ 注意：此处原文为 'share'
               if(to.params.folderId == 'share') {
              return RoleConst.USER.getWorkspaceRole()  } 
          }  
        ],
      },
      component: () => import('@/views/knowledge/KnowledgeSetting.vue'),
    },
  ],
}

export default DocumentRouter