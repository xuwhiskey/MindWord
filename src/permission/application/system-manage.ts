import {hasPermission} from '@/utils/permission/index'
import {PermissionConst, RoleConst} from '@/utils/permission/data'

const systemManage = {
    create: () => false,
    folderCreate: () => false,
    edit: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_EDIT
            ],
            'OR'
    ),
    folderEdit: () => false,
    export: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_EXPORT
            ],
            'OR'
    ),
    delete: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_DELETE     
            ],
            'OR'
    ),
    folderDelete: () => false,
    overview_embed: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_OVERVIEW_EMBED
            ],
            'OR'
    ),
    overview_access: () => 
      hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_OVERVIEW_ACCESS
            ],
            'OR'
    ),
    overview_display: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_OVERVIEW_DISPLAY
            ],
            'OR'
    ),
    overview_api_key: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_OVERVIEW_API_KEY
            ],
            'OR'
    ),
    application_chat_user_edit: () => 
        hasPermission(
            [
              RoleConst.ADMIN,
              PermissionConst.RESOURCE_APPLICATION_CHAT_USER_EDIT
            ],
            'OR'
    ),    
}