<template>
  <div class="question-content item-content mb-16 lighter">
    <div class="content gemini-thinking p-12-16">
      <span class="thinking-text">{{ text }}</span>
      <span class="dotting"></span>
    </div>
    <div class="avatar ml-8" v-if="application.show_user_avatar">
      <el-image
        v-if="application.user_avatar"
        :src="application.user_avatar"
        alt=""
        fit="cover"
        style="width: 28px; height: 28px; display: block; border-radius: 50%;"
      />
      <el-avatar v-else :size="28">
        <img src="@/assets/icon_g_user.svg" style="width: 50%" alt="" />
      </el-avatar>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  text: string
  application: any
  type: 'log' | 'ai-chat' | 'debug-ai-chat'
}>()
</script>

<style lang="scss" scoped>
.question-content {
  display: flex;
  justify-content: flex-end;
  padding-left: var(--padding-left);
  width: 100%;
  box-sizing: border-box;

  .gemini-thinking {
    /* 使用极淡的灰色背景，或者直接透明 */
    background: #f0f4f9; 
    color: #444746;
    padding: 10px 16px;
    border-radius: 18px 18px 4px 18px;
    font-size: 14px;
    display: flex;
    align-items: center;
    
    .thinking-text {
        margin-right: 4px;
    }
  }
}

/* 简单的点点点动画 */
.dotting {
  display: inline-block; 
  min-width: 2px; 
  min-height: 2px;
  box-shadow: 2px 0 currentColor, 6px 0 currentColor, 10px 0 currentColor; 
  animation: dot 4s infinite step-start both;
  margin-left: 4px;
}

@keyframes dot {
  25% { box-shadow: none; }
  50% { box-shadow: 2px 0 currentColor; }
  75% { box-shadow: 2px 0 currentColor, 6px 0 currentColor; }
}

@media only screen and (max-width: 768px) {
  /* 移动端适配保持不变 */
}
</style>