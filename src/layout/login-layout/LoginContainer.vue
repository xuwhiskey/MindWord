<template>
  <div class="login-form-wrapper">
    <div class="login-header text-center">
      <div class="logo-box mb-16">
        <slot name="logo">
          <LogoFull height="56px" />
        </slot>
      </div>
      <div class="sub-title" v-if="subTitle">
        <span class="sub-title-text">{{ subTitle }}</span>
      </div>
    </div>
    
    <div class="gemini-login-card">
      <slot></slot>
    </div>
  </div>
</template>
<script setup lang="ts">
defineProps({
  title: String,
  subTitle: String,
})
</script>
<style lang="scss" scoped>
.login-form-wrapper {
  width: 448px; /* 标准宽度 */
  padding: 0 24px;

  .login-header {
    margin-bottom: 40px;
    
    .sub-title-text {
      font-size: 18px;
      color: #444746;
    }
  }

  .gemini-login-card {
    background: #ffffff;
    padding: 40px 32px; /* 增加内边距 */
    border-radius: 28px; /* 超大圆角 */
    border: 1px solid #e0e3e7; /* 极淡边框替代浓重阴影，或者使用下面的阴影 */
    /* box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1), 0 1px 2px 0 rgba(0, 0, 0, 0.06); */
    
    @media (max-width: 600px) {
      border: none;
      padding: 20px 0;
      background: transparent;
    }
  }
}
</style>