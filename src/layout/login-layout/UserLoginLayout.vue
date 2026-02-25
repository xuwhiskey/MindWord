<template>
  <div class="user-login-wrap flex-center">
    <div class="w-full h-full flex-center">
      <slot></slot>
    </div>
  </div>
</template>
<script setup lang="ts"></script>
<style lang="scss" scoped>
.user-login-wrap {
  height: 100vh;
  /* 可以使用一张极简的抽象几何图作为背景，或者纯色 */
  background: #f0f4f9; 
  /* 如果有特定的背景图： */
  /* background: url('@/assets/chat/icon_chat_login_bg.png') no-repeat center center / cover; */
}
</style>