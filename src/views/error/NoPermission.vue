<template>
  <div class="gemini-error-page">
    <div class="content-box">
      <img src="@/assets/icon_g_404.png" class="error-img" alt="403" />
      
      <div class="text-area">
        <h2 class="error-code">403</h2>
        <h4 class="error-title">{{ $t('common.notFound.NoPermission') || '访问受限' }}</h4>
        <p class="error-desc">抱歉，您当前的身份没有权限访问此区域。</p>
        
        <div class="btn-group">
          <el-button round size="large" @click="goBack">返回上一页</el-button>
          <el-button type="primary" round size="large" @click="goHome">返回首页</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

const goBack = () => router.back()
const goHome = () => router.push('/')
</script>

<style lang="scss" scoped>
$primary-purple: #9C27B0;
$bg-color: #F8F9FA;
$text-main: #1F2329;
$text-sub: #646A73;

.gemini-error-page {
  // 如果是作为组件嵌入在内容区，可以使用 min-height 替代 height: 100vh
  min-height: calc(100vh - 100px); 
  width: 100%;
  background: transparent; // 嵌入式通常透明背景
  display: flex;
  align-items: center;
  justify-content: center;

  .content-box {
    text-align: center;
    max-width: 480px;

    .error-img {
      width: 100%;
      max-width: 280px;
      margin-bottom: 24px;
      // 403 图片通常不需要浮动，静态一点
    }

    .text-area {
      .error-code {
        font-size: 56px;
        font-weight: 800;
        color: $text-main;
        margin: 0 0 8px;
        opacity: 0.1;
      }
      .error-title {
        font-size: 22px;
        font-weight: 700;
        color: $text-main;
        margin-bottom: 12px;
      }
      .error-desc {
        font-size: 14px;
        color: $text-sub;
        margin-bottom: 32px;
      }
      .btn-group {
        display: flex;
        justify-content: center;
        gap: 16px;
        
        :deep(.el-button--primary) {
          background-color: $primary-purple;
          border-color: $primary-purple;
        }
        :deep(.el-button:not(.el-button--primary):hover) {
          color: $primary-purple;
          border-color: lighten($primary-purple, 20%);
          background-color: #F3E5F5;
        }
      }
    }
  }
}
</style>