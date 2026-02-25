<template>
  <div class="gemini-error-page">
    <div class="content-box">
      <img src="@/assets/icon_g_404.png" class="error-img" alt="404" />
      
      <div class="text-area">
        <h2 class="error-code">404</h2>
        <h4 class="error-title">{{ $t('common.notFound.title') || '页面迷航' }}</h4>
        <p class="error-desc">抱歉，您访问的页面似乎无效。</p>
        
        <el-button type="primary" round size="large" @click="goHome">
          返回首页
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

const goHome = () => {
  router.push('/')
}
</script>

<style lang="scss" scoped>
// 提取的公共配色变量
$primary-purple: #9C27B0;
$bg-color: #F8F9FA;
$text-main: #1F2329;
$text-sub: #646A73;

.gemini-error-page {
  height: 100vh;
  width: 100vw;
  background: $bg-color;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;

  // 背景装饰圆
  &::before {
    content: '';
    position: absolute;
    top: -10%;
    right: -10%;
    width: 600px;
    height: 600px;
    background: radial-gradient(circle, rgba(156, 39, 176, 0.05) 0%, transparent 70%);
    border-radius: 50%;
    z-index: 0;
  }

  .content-box {
    position: relative;
    z-index: 1;
    text-align: center;
    max-width: 480px;
    padding: 0 20px;

    .error-img {
      width: 100%;
      max-width: 320px;
      margin-bottom: 32px;
      filter: drop-shadow(0 10px 20px rgba(156, 39, 176, 0.15)); // 给图片增加淡紫色投影
      animation: float 6s ease-in-out infinite;
    }

    .text-area {
      .error-code {
        font-size: 64px;
        font-weight: 800;
        color: $primary-purple; // 紫色高亮
        margin: 0;
        line-height: 1;
        opacity: 0.15; // 淡化作为背景字
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -180%);
        z-index: -1;
      }

      .error-title {
        font-size: 24px;
        font-weight: 700;
        color: $text-main;
        margin: 0 0 12px;
      }

      .error-desc {
        font-size: 14px;
        color: $text-sub;
        margin: 0 0 32px;
        line-height: 1.6;
      }
      
      :deep(.el-button--primary) {
        background-color: $primary-purple;
        border-color: $primary-purple;
        padding: 12px 36px;
        box-shadow: 0 8px 16px rgba(156, 39, 176, 0.2);
        transition: all 0.3s;
        
        &:hover {
          background-color: lighten($primary-purple, 5%);
          transform: translateY(-2px);
          box-shadow: 0 12px 20px rgba(156, 39, 176, 0.3);
        }
      }
    }
  }
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}
</style>