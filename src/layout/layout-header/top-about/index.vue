<template>
  <div class="flex align-center">
    <div class="icon-group flex align-center">
      <el-tooltip effect="dark" :content="$t('layout.github')" placement="bottom" v-if="theme.themeInfo?.showProject">
        <div class="icon-btn" @click="toUrl(theme.themeInfo?.projectUrl)">
          <AppIcon iconName="app-github" style="font-size: 20px"></AppIcon>
        </div>
      </el-tooltip>

      <el-tooltip effect="dark" :content="$t('layout.wiki')" placement="bottom" v-if="theme.themeInfo?.showUserManual">
        <div class="icon-btn" @click="toUrl(theme.themeInfo?.userManualUrl)">
          <AppIcon iconName="app-user-manual" style="font-size: 20px"></AppIcon>
        </div>
      </el-tooltip>

      <el-tooltip effect="dark" :content="$t('layout.forum')" placement="bottom" v-if="theme.themeInfo?.showForum">
        <div class="icon-btn" @click="toUrl(theme.themeInfo?.forumUrl)">
          <AppIcon iconName="app-help" style="font-size: 20px"></AppIcon>
        </div>
      </el-tooltip>
    </div>
  </div>
</template>

<script setup lang="ts">
import useStore from '@/stores'
import { EditionConst } from '@/utils/permission/data';
const { theme } = useStore()
function toUrl(url: string) { window.open(url, '_blank') }
</script>

<style scoped lang="scss">
.gemini-gradient-btn {
  background: linear-gradient(135deg, #1A73E8 0%, #8E24AA 100%);
  border: none;
  color: #ffffff;
  font-weight: 500;
  transition: opacity 0.3s;
  height: 36px;
  padding: 0 20px;
  
  &:hover, &:focus {
    opacity: 0.9;
    color: #fff;
    background: linear-gradient(135deg, #1A73E8 0%, #8E24AA 100%); /* 保持渐变 */
  }
}

.icon-group {
  .icon-btn {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    margin-left: 4px;
    cursor: pointer;
    color: #444746;
    transition: background-color 0.2s;
    
    &:hover {
      background-color: #f0f4f9;
      color: #1f1f1f;
    }
  }
}
</style>