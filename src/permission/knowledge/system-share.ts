import { hasPermission } from '@/utils/permission/index'
import { ComplexPermission } from '@/utils/permission/type'
import { EditionConst, PermissionConst, RoleConst } from '@/utils/permission/data'
const share = {
  is_share: () => false,
  create: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_CREATE
      ],
      'OR'
    ),
  sync: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_SYNC
      ],
      'OR'
    ),
  vector: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_VECTOR
      ],
      'OR'
    ),
  generate: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_GENERATE
      ],
      'OR'
    ),
  edit: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_EDIT
      ],
      'OR'
    ),
  export: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_EXPORT
      ],
      'OR'
    ),
  delete: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_DELETE
      ],
      'OR'
    ),
  
  doc_create: () => true, // 去除权限限制，始终允许上传文档
  doc_vector: () => true, // 去除权限限制，始终允许向量化
  doc_generate: () => true, // 去除权限限制，始终允许生成问题
  doc_migrate: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_DOCUMENT_MIGRATE
      ],
      'OR'
    ),
  doc_edit: () => true, // 去除权限限制，始终允许编辑文档
  doc_sync: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_DOCUMENT_SYNC
      ],
      'OR'
    ),
  doc_delete: () => true, // 去除权限限制，始终允许删除文档
  doc_export: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_DOCUMENT_EXPORT
      ],
      'OR'
    ),
  doc_download: () => 
    hasPermission (
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_DOCUMENT_DOWNLOAD_SOURCE_FILE
      ],
      'OR'
    ),
  knowledge_chat_user_edit: () =>
    hasPermission(
      [
        RoleConst.ADMIN,
        PermissionConst.SHARED_KNOWLEDGE_CHAT_USER_EDIT
      ],
      'OR'
    )
    ,
  folderCreate: () => false,
  folderEdit: () => false,
  folderDelete: () => false,
}
export default share
