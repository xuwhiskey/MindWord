<template>


  <Transition name="fade">
    <div v-if="isVisible" class="modal-overlay" @click.self="closeModal">
      <Transition name="slide-up">
        <div v-if="isVisible" class="modal-content">

          <div class="modal-header">
            <h2 class="gemini-title">
              <span class="sparkle">✨</span> 关于平台
            </h2>
            <button class="close-btn" @click="closeModal">×</button>
          </div>

          <div class="modal-body">

            <div class="section intro">
              <p>
                这是一个由 AI 驱动的下一代智能体工作流平台。我们要让复杂的任务编排变得像聊天一样简单。
                <br>
                <span class="tag">联系作者：xuwhiskey@163.com</span>
              </p>
            </div>

            <hr class="divider" />

            <div class="section credits">
              <h3>核心驱动 & 致谢</h3>
              <p class="subtitle">感谢开源社区提供的强大基石与灵感：</p>

              <div class="grid-links">
                <a href="https://github.com/songquanpeng/one-api" target="_blank" class="credit-card">
                  <span class="icon">🔌</span>
                  <div class="info">
                    <strong>One API</strong>
                    <span>大模型接口管理与分发</span>
                  </div>
                </a>

                <a href="https://github.com/milvus-io/milvus" target="_blank" class="credit-card">
                  <span class="icon">🧠</span>
                  <div class="info">
                    <strong>Milvus</strong>
                    <span>向量数据库 / 长期记忆支持</span>
                  </div>
                </a>

                <a href="https://github.com/1Panel-dev/MaxKB" target="_blank" class="credit-card">
                  <span class="icon">🎨</span>
                  <div class="info">
                    <strong>1Panel-dev/MaxKB</strong>
                    <span>前端交互与知识库设计参考</span>
                  </div>
                </a>

                 <a href="https://github.com/openclaw/openclaw" target="_blank" class="credit-card">
                  <span class="icon">🤖</span>
                  <div class="info">
                    <strong>OpenClaw</strong>
                    <span>Skill 技能执行机制参考</span>
                  </div>
                </a>
              </div>
            </div>

            <hr class="divider" />

            <div class="section legal">
              <div class="tabs">
                <button
                  :class="{ active: activeTab === 'privacy' }"
                  @click="activeTab = 'privacy'"
                >隐私政策</button>
                <button
                  :class="{ active: activeTab === 'terms' }"
                  @click="activeTab = 'terms'"
                >服务条款</button>
              </div>

              <div v-if="activeTab === 'privacy'" class="legal-text">
                <h4>1. 数据收集与使用</h4>
                <p>我们非常重视您的隐私。本平台仅收集为了提供服务所必须的数据（如您的工作流配置、对话历史）。</p>
                <h4>2. 第三方服务 (OneAPI)</h4>
                <p>为了实现 AI 功能，您的输入数据将通过 <strong>OneAPI</strong> 接口加密传输至相关的大模型提供商（如 OpenAI, Anthropic 等）。我们承诺不会将您的私有数据出售给第三方。</p>
                <h4>3. 数据安全</h4>
                <p>如果您使用的是私有化部署版本，所有业务数据（除必要的 AI 推理请求外）均存储在您的本地服务器/私有云中。</p>
              </div>

              <div v-if="activeTab === 'terms'" class="legal-text">
                <h4>1. 免责声明 (AI 幻觉)</h4>
                <p>本平台提供的回答由人工智能生成。AI 可能会产生错误、误导性或虚构的信息（即"幻觉"）。<strong>请勿将 AI 生成的建议作为法律、医疗或财务的唯一依据。</strong></p>

                <h4>2. 使用规范</h4>
                <p>严禁使用本平台生成非法、仇恨言论或违反当地法律法规的内容。违者将被终止服务。</p>

                <h4>3. 知识产权</h4>
                <p>本平台的 UI 设计、品牌标识及非开源业务逻辑受版权法保护。任何未经授权的商业克隆行为将保留追究法律责任的权利。</p>

                <h4>4. 开源协议</h4>
                <p>本项目核心源码遵循 <strong>GNU General Public License v3.0 (GPL-3.0)</strong> 开源协议。</p>
              </div>
            </div>

          </div>

          <div class="modal-footer">
            Copyright © 2026 MindWord. All Rights Reserved.
          </div>
        </div>
      </Transition>
    </div>
  </Transition>
</template>

<script setup>
import { ref } from 'vue';

const isVisible = ref(false);
const activeTab = ref('privacy');

const openModal = () => {
  isVisible.value = true;
};

const closeModal = () => {
  isVisible.value = false;
};

defineExpose({ openModal });
</script>

<style scoped>
/* Gemini Style Design System
  核心特点：圆角、阴影、渐变、留白
*/

/* 触发按钮样式 (示例) */
.setting-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 16px;
  cursor: pointer;
  border-radius: 8px;
  transition: background 0.2s;
}
.setting-item:hover {
  background-color: #f5f5f5;
}

/* 遮罩层 - 磨砂质感 */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(4px); /* 核心：背景模糊 */
  z-index: 9999;
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 弹窗主体 */
.modal-content {
  background: #ffffff;
  width: 90%;
  max-width: 600px;
  max-height: 85vh;
  border-radius: 24px; /* 大圆角 */
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

/* 头部 */
.modal-header {
  padding: 24px 32px 10px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: linear-gradient(to bottom, #fff, #fefefe);
}

.gemini-title {
  font-size: 24px;
  font-weight: 600;
  margin: 0;
  background: linear-gradient(90deg, #4285F4, #9B72CB, #D96570); /* Gemini 渐变色 */
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  display: flex;
  align-items: center;
  gap: 8px;
}

.sparkle {
  -webkit-text-fill-color: initial; /* Emoji 不受渐变影响 */
  font-size: 20px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 28px;
  color: #666;
  cursor: pointer;
  line-height: 1;
}

/* 滚动内容区 */
.modal-body {
  padding: 10px 32px 32px;
  overflow-y: auto;
  color: #3c4043;
}

.intro {
  margin-bottom: 20px;
  line-height: 1.6;
}

.tag {
  display: inline-block;
  background: #e8f0fe;
  color: #1967d2;
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
  margin-top: 8px;
}

.divider {
  border: none;
  height: 1px;
  background: #f1f3f4;
  margin: 24px 0;
}

/* 致谢卡片 */
.subtitle {
  color: #5f6368;
  font-size: 14px;
  margin-bottom: 16px;
}

.grid-links {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.credit-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border: 1px solid #e0e0e0;
  border-radius: 16px;
  text-decoration: none;
  color: inherit;
  transition: all 0.2s ease;
}

.credit-card:hover {
  background: #f8f9fa;
  border-color: #d2d2d2;
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(0,0,0,0.05);
}

.credit-card .icon {
  font-size: 20px;
}

.credit-card .info {
  display: flex;
  flex-direction: column;
}

.credit-card strong {
  font-size: 14px;
  color: #202124;
}

.credit-card span {
  font-size: 11px;
  color: #5f6368;
}

/* 法律条款 Tab */
.tabs {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
  border-bottom: 1px solid #f1f3f4;
}

.tabs button {
  background: none;
  border: none;
  padding: 8px 0;
  cursor: pointer;
  color: #5f6368;
  font-weight: 500;
  position: relative;
}

.tabs button.active {
  color: #1967d2;
}

.tabs button.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  width: 100%;
  height: 2px;
  background: #1967d2;
}

.legal-text {
  font-size: 13px;
  line-height: 1.6;
  color: #5f6368;
  background: #f8f9fa;
  padding: 16px;
  border-radius: 12px;
}

.legal-text h4 {
  color: #202124;
  margin: 12px 0 4px;
  font-size: 14px;
}
.legal-text h4:first-child { margin-top: 0; }

.modal-footer {
  padding: 16px;
  text-align: center;
  font-size: 12px;
  color: #9aa0a6;
  border-top: 1px solid #f1f3f4;
  background: #fff;
}

/* 动画效果 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-up-enter-active,
.slide-up-leave-active {
  transition: all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1); /* 弹簧效果 */
}
.slide-up-enter-from,
.slide-up-leave-to {
  opacity: 0;
  transform: translateY(20px) scale(0.95);
}
</style>
