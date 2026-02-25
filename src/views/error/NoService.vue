<template>
  <div class="gemini-error-page">
    <div class="content-box">
      <img src="@/assets/icon_g_500.png" class="error-img" alt="500" />
      
      <div class="text-area">
        <h4 class="error-title">{{ $t('common.notFound.NoService') || '服务异常' }}</h4>
        <p class="error-desc">服务器遇到了一些问题，正如履薄冰地处理中。<br/>请稍后重试。</p>
        
        <el-button type="primary" icon="Refresh" round size="large" @click="handleRetry">
          刷新页面
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Refresh } from '@element-plus/icons-vue' // 假设使用了 Element Plus 图标

const handleRetry = () => {
  window.location.reload()
}
</script>

<style lang="scss" scoped>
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
  
  .content-box {
    text-align: center;
    max-width: 500px;
    padding: 40px;
    background: #FFF;
    border-radius: 24px;
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.04); // 500错误通常加个卡片底，显得正式

    .error-img {
      width: 100%;
      max-width: 300px;
      margin-bottom: 24px;
    }

    .text-area {
      .error-title {
        font-size: 24px;
        font-weight: 700;
        color: $text-main;
        margin: 0 0 16px;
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
        padding: 12px 40px;
        transition: transform 0.2s;
        
        &:active {
          transform: scale(0.96);
        }
      }
    }
  }
}
</style>