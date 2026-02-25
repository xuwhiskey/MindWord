<template>
  <el-dropdown trigger="click" type="primary" popper-class="gemini-dropdown-popper">
    <div class="user-trigger flex-center cursor">
      <el-avatar 
        :size="32" 
        class="user-avatar"
        :style="{ backgroundColor: getUserColor(user.userInfo?.username), color: '#fff', fontSize: '16px', fontWeight: '600' }"
      >
        {{ getUserInitial(user.userInfo?.username) }}
      </el-avatar>
      
      <el-icon class="ml-4 el-icon--right dropdown-icon">
        <CaretBottom />
      </el-icon>
    </div>

    <template #dropdown>
      <el-dropdown-menu class="gemini-avatar-dropdown">
        <div class="user-info-header flex align-center">
          <div class="mr-12 flex align-center">
             <el-avatar 
              :size="40"
              :style="{ backgroundColor: getUserColor(user.userInfo?.username), color: '#fff', fontSize: '20px', fontWeight: '600' }"
            >
              {{ getUserInitial(user.userInfo?.username) }}
            </el-avatar>
          </div>
          <div style="flex: 1; overflow: hidden;">
            <p class="user-name-large ellipsis">{{ user.userInfo?.username }}</p>
            <template v-if="user.userInfo?.role_name && user.userInfo.role_name.length > 0">
              <TagGroup
                size="small"
                :tags="user.userInfo?.role_name"
                v-if="hasPermission([EditionConst.IS_EE, EditionConst.IS_PE], 'OR')"
                class="mt-4"
              />
            </template>
          </div>
        </div>
        
        <div class="dropdown-divider"></div>

        <el-dropdown-item class="gemini-dropdown-item"
          @click="router.push({ path: `/system/user` })"
          v-if="user.isEE() && hasPermission([RoleConst.EXTENDS_ADMIN, RoleConst.EXTENDS_WORKSPACE_MANAGE, RoleConst.ADMIN, RoleConst.WORKSPACE_MANAGE], 'OR')"
        >
          <div class="flex-between w-full">
            <span class="item-label">{{ $t('views.system.title') }}</span>
            <AppIcon iconName="app-go" style="font-size: 14px; opacity: 0.5;"></AppIcon>
          </div>
        </el-dropdown-item>
        
        <el-dropdown-item class="gemini-dropdown-item" @click="openResetPassword"
           v-if="hasPermission(new ComplexPermission([RoleConst.ADMIN, RoleConst.WORKSPACE_MANAGE, RoleConst.USER], [PermissionConst.CHANGE_PASSWORD], [], 'OR'), 'OR')"
        >
           {{ $t('views.login.resetPassword') }}
        </el-dropdown-item>

        <el-dropdown-item class="gemini-dropdown-item" style="padding: 0" @click.stop
           v-if="hasPermission(new ComplexPermission([RoleConst.ADMIN, RoleConst.WORKSPACE_MANAGE, RoleConst.USER], [PermissionConst.SWITCH_LANGUAGE], [], 'OR'), 'OR')"
        >
           <el-dropdown class="w-full" trigger="hover" placement="left-start" popper-class="gemini-sub-dropdown">
              <div class="flex-between w-full gemini-sub-trigger">
                 <span> {{ $t('layout.language') }}</span>
                 <el-icon><ArrowRight /></el-icon>
              </div>
              <template #dropdown>
                  <el-dropdown-menu style="width: 180px">
                    <el-dropdown-item
                      v-for="(lang, index) in langList"
                      :key="index"
                      :value="lang.value"
                      @click="changeLang(lang.value)"
                      class="flex-between gemini-dropdown-item"
                    >
                      <span :class="lang.value === user.userInfo?.language ? 'primary-text' : ''">{{ lang.label }}</span>
                      <el-icon v-if="lang.value === user.userInfo?.language" class="primary-text"><Check /></el-icon>
                    </el-dropdown-item>
                  </el-dropdown-menu>
              </template>
           </el-dropdown>
        </el-dropdown-item>

        <el-dropdown-item class="gemini-dropdown-item" @click="aboutModalRef?.openModal()">
         <div class="flex-between w-full">                                                                                                              
            <span class="item-label">关于我们</span>                                                                                                     
            <span style="font-size: 12px; opacity: 0.5;">v1.0.0</span>                                                                                   
         </div>
        </el-dropdown-item>

        <div class="dropdown-divider"></div>

        <el-dropdown-item
          class="gemini-dropdown-item upgrade-item"
          @click="licenseDialogRef?.open()"
          v-if="!user.isEE()"
        >
          <div class="flex-between w-full">
            <span class="item-label">升级 Pro 企业版</span>
            <el-icon style="color: #f59e0b;"><Star /></el-icon>
          </div>
        </el-dropdown-item>

        <el-dropdown-item class="gemini-dropdown-item logout-item" @click="logout">
          {{ $t('layout.logout') }}
        </el-dropdown-item>
      </el-dropdown-menu>
    </template>
  </el-dropdown>
  <ResetPassword ref="resetPasswordRef"></ResetPassword>
  <AboutModal ref="aboutModalRef"></AboutModal>
  <LicenseActivationDialog ref="licenseDialogRef"></LicenseActivationDialog>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import useStore from '@/stores'
import { useRouter } from 'vue-router'
import ResetPassword from './ResetPassword.vue'
import AboutModal from './AboutModal.vue'
import LicenseActivationDialog from './LicenseActivationDialog.vue'
import { ComplexPermission } from '@/utils/permission/type'
import { langList } from '@/locales/index'
import { hasPermission } from '@/utils/permission'
import { PermissionConst, RoleConst, EditionConst } from '@/utils/permission/data'
import { CaretBottom, ArrowRight, Check, Star } from '@element-plus/icons-vue'

const { user, login } = useStore()
const router = useRouter()
const resetPasswordRef = ref<InstanceType<typeof ResetPassword>>()
const aboutModalRef = ref<InstanceType<typeof AboutModal>>()
const licenseDialogRef = ref<InstanceType<typeof LicenseActivationDialog>>()

// 1. 定义一组好看的 Gemini/Google 风格配色
const AVATAR_COLORS = [
  '#4285F4', // Google Blue
  '#DB4437', // Google Red
  '#0F9D58', // Google Green
  '#AB47BC', // Purple
  '#00ACC1', // Cyan
  '#FF7043', // Deep Orange
  '#5C6BC0', // Indigo
  '#EF6C00', // Orange
];

// 2. 根据用户名生成固定的颜色索引
const getUserColor = (name?: string) => {
  if (!name) return AVATAR_COLORS[0];
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  const index = Math.abs(hash % AVATAR_COLORS.length);
  return AVATAR_COLORS[index];
};

// 3. 获取用户首字母并大写
const getUserInitial = (name?: string) => {
  if (!name) return 'U';
  return name.charAt(0).toUpperCase();
};

const changeLang = (lang: string) => { user.postUserLanguage(lang) }
const openResetPassword = () => { resetPasswordRef.value?.open() }
const logout = () => {
  const currentPath = router.currentRoute.value.fullPath
  login.logout().then(() => {
    router.push({ name: 'login', query: { redirect: currentPath } })
  })
}

onMounted(() => { if (user.userInfo?.is_edit_password) { /* ... */ } })
</script>

<style lang="scss" scoped>
.user-trigger {
  padding: 4px 8px;
  border-radius: 20px;
  transition: background-color 0.2s;
  display: flex;
  align-items: center;
  
  &:hover {
    background-color: #f0f4f9;
  }
  
  .username-text {
    font-weight: 500;
    color: #444746;
    font-size: 14px;
    margin-left: 8px;
  }
  
  .dropdown-icon {
    color: #747775;
    margin-left: 4px;
  }
}

.gemini-avatar-dropdown {
  width: 260px;
  padding: 8px;
  border-radius: 16px;
  
  .user-info-header {
    padding: 12px 16px;
    background-color: #f8f9fa;
    border-radius: 12px;
    margin-bottom: 8px;
  }

  .user-name-large {
    font-weight: 600;
    color: #1f1f1f;
    font-size: 16px;
    margin-bottom: 4px;
  }

  .dropdown-divider {
    height: 1px;
    background-color: #e0e3e7;
    margin: 4px 0;
  }
}

:deep(.gemini-dropdown-item) {
  border-radius: 8px;
  margin: 2px 0;
  padding: 10px 12px;
  color: #444746;
  
  &:hover {
    background-color: #f0f4f9;
    color: #1f1f1f;
  }
  
  &.logout-item {
    color: #b3261e;
    &:hover {
      background-color: #fce8e6;
    }
  }

  &.upgrade-item {
    color: #b45309;
    &:hover {
      background-color: #fef3c7;
    }
  }
}

.primary-text {
  color: var(--el-color-primary);
  font-weight: 600;
}

.gemini-sub-trigger {
    padding: 10px 12px;
    line-height: normal;
}
</style>