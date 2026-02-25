<template>
  <div class="app-layout gemini-system-layout">
    <div class="app-header">
      <SystemHeader />
    </div>
    <div class="app-main">
      <div class="system-layout">
        <div class="system-sidebar">
          <div class="sidebar-header">
            <el-button
              class="back-btn"
              text
              @click="goBack"
            >
              <el-icon><ArrowLeft /></el-icon>
              <span class="back-text">返回应用</span>
            </el-button>
            <h3 class="system-title">系统管理</h3>
          </div>
          <div class="sidebar-menu mt-4">
            <div 
              v-for="menu in systemMenus" 
              :key="menu.path"
              class="menu-item-pill"
              :class="{ active: currentPath === menu.path }"
              @click="goToMenu(menu.path)"
            >
              <el-icon><component :is="menu.icon" /></el-icon>
              <span>{{ menu.title }}</span>
            </div>
          </div>
        </div>
        <div class="system-content-wrapper">
          <div class="system-card">
            <router-view />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import SystemHeader from '@/layout/layout-header/SystemHeader.vue'
import { User, Setting, Document, ArrowLeft, Key, Monitor, Operation } from '@element-plus/icons-vue'

const router = useRouter()
const route = useRoute()
const currentPath = computed(() => route.path)
const systemMenus = ref([
  { path: '/system/user', title: '用户管理', icon: 'User' },
  { path: '/system/workspace', title: '工作空间', icon: 'Setting' },
  { path: '/system/role', title: '角色管理', icon: 'Key' },
  { path: '/system/resource-management', title: '资源管理', icon: 'Document' },
  { path: '/system/database-operations', title: '数据库操作', icon: 'Operation' },
  { path: '/system/operate-log', title: '操作日志', icon: 'Monitor' }
])
const goToMenu = (path: string) => { router.push(path) }
const goBack = () => { router.push('/application') }
</script>

<style lang="scss" scoped>
.gemini-system-layout {
  background-color: #f8f9fa;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.system-layout {
  display: flex;
  height: 100%;
}

.system-sidebar {
  width: 260px;
  background: transparent;
  padding: 16px;
  display: flex;
  flex-direction: column;

  .sidebar-header {
    padding: 0 12px 16px;
    
    .back-btn {
      color: #444746;
      font-weight: 500;
      padding: 0;
      height: auto;
      margin-bottom: 16px;
      &:hover { color: var(--el-color-primary); }
    }
    
    .system-title {
      font-size: 22px;
      margin: 0;
      font-weight: 400;
      color: #1f1f1f;
    }
  }

  .menu-item-pill {
    display: flex;
    align-items: center;
    padding: 12px 24px;
    margin-bottom: 4px;
    cursor: pointer;
    border-radius: 28px; /* 全胶囊 */
    color: #444746;
    font-weight: 500;
    font-size: 14px;
    transition: background-color 0.2s;

    .el-icon {
      margin-right: 12px;
      font-size: 18px;
    }

    &:hover {
      background-color: #f0f4f9;
      color: #1f1f1f;
    }

    &.active {
      background-color: #c2e7ff;
      color: #001d35;
      font-weight: 600;
    }
  }
}

.system-content-wrapper {
  flex: 1;
  padding: 16px 24px 24px 0;
  overflow: hidden;
  
  .system-card {
    background: #fff;
    border-radius: 24px; /* 大圆角卡片 */
    height: 100%;
    overflow: auto;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    padding: 24px;
  }
}
</style>