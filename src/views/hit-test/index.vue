<template>
  <div class="gemini-layout">
    <header class="gemini-header">
      <div class="header-left">
        <el-button class="nav-btn" text circle @click="goBack">
          <el-icon :size="20"><ArrowLeft /></el-icon>
        </el-button>
        <div class="title-group">
          <h1 class="main-title">{{ $t('views.application.hitTest.title') }}</h1>
          <span class="sub-badge">{{ $t('views.application.hitTest.text') }}</span>
        </div>
      </div>
      
      <div class="header-right">
        <el-popover
          v-model:visible="popoverVisible"
          placement="bottom-end"
          :width="420"
          trigger="click"
          popper-class="gemini-popover"
          :show-arrow="false"
          :offset="12"
        >
          <template #reference>
            <el-button class="setting-trigger" :type="popoverVisible ? 'primary' : 'default'" text round>
              <el-icon class="mr-1"><Setting /></el-icon>
              <span>{{ $t('common.setting') }}</span>
            </el-button>
          </template>
          
          <div class="setting-panel">
            <div class="panel-section">
              <div class="section-label">{{ $t('views.application.dialog.selectSearchMode') }}</div>
              <div class="mode-grid">
                <div 
                  v-for="mode in ['embedding', 'keywords', 'blend']" 
                  :key="mode"
                  class="mode-item" 
                  :class="{ active: cloneForm.search_mode === mode }"
                  @click="selectMode(mode)"
                >
                  <div class="check-icon" v-if="cloneForm.search_mode === mode">
                    <el-icon><Check /></el-icon>
                  </div>
                  <div class="mode-name">
                    {{ $t(`views.application.dialog.${mode === 'embedding' ? 'vectorSearch' : mode === 'keywords' ? 'fullTextSearch' : 'hybridSearch'}`) }}
                  </div>
                  <div class="mode-desc">
                    {{ $t(`views.application.dialog.${mode === 'embedding' ? 'vectorSearchTooltip' : mode === 'keywords' ? 'fullTextSearchTooltip' : 'hybridSearchTooltip'}`) }}
                  </div>
                </div>
              </div>
            </div>

            <div class="panel-section">
              <div class="slider-group">
                <div class="slider-row">
                  <span class="label">{{ $t('views.application.dialog.similarityThreshold') }}</span>
                  <div class="slider-control">
                    <el-slider 
                      v-model="cloneForm.similarity" 
                      :min="0" 
                      :max="cloneForm.search_mode === 'blend' ? 2 : 1" 
                      :step="0.1" 
                      size="small"
                      :format-tooltip="(val) => val.toFixed(1)"
                    />
                    <span class="value-text">{{ cloneForm.similarity.toFixed(1) }}</span>
                  </div>
                </div>
                <div class="slider-row">
                  <span class="label">{{ $t('views.application.dialog.topReferences') }}</span>
                  <div class="slider-control">
                    <el-input-number 
                      v-model="cloneForm.top_number" 
                      :min="1" 
                      :max="10000" 
                      controls-position="right" 
                      size="small" 
                      class="minimal-input"
                    />
                  </div>
                </div>
              </div>
            </div>

            <div class="panel-actions">
              <el-button text @click="popoverVisible = false">{{ $t('common.cancel') }}</el-button>
              <el-button type="primary" round @click="saveSettings">{{ $t('common.confirm') }}</el-button>
            </div>
          </div>
        </el-popover>
      </div>
    </header>

    <main class="gemini-main" v-loading="loading" element-loading-background="rgba(240, 244, 249, 0.5)">
      <el-scrollbar ref="scrollRef">
        <div class="scroll-inner">
          
          <div class="chat-paper">
            
            <transition name="fade-slide">
              <div v-if="first" class="welcome-state">
                <div class="brand-logo">
                  <img :src="emptyImg" alt="Welcome" />
                </div>
                <h2>{{ $t('views.application.hitTest.emptyMessage1') }}</h2>
              </div>
            </transition>

            <div v-if="!first" class="conversation-stream">
              <div class="user-query-block" v-if="questionTitle">
                <div class="avatar-wrapper">
                  <el-avatar :size="32" class="user-avatar">
                    <el-icon><UserFilled /></el-icon>
                  </el-avatar>
                </div>
                <div class="query-bubble">{{ questionTitle }}</div>
              </div>

              <div class="results-container">
                <div class="results-header" v-if="paragraphDetail.length > 0">
                  <span class="sparkle-icon">✨</span>
                  <span>{{ $t('views.application.hitTest.resultLabel', { count: paragraphDetail.length }) || 'Search Results' }}</span>
                </div>

                <el-empty
                  v-if="paragraphDetail.length == 0"
                  :description="$t('views.application.hitTest.emptyMessage2')"
                  :image-size="120"
                  class="no-result-empty"
                />

                <div class="cards-grid" v-else>
                  <div 
                    v-for="(item, index) in paragraphDetail"
                    :key="index"
                    class="gemini-card"
                    :class="{ 'disabled': !item.is_active }"
                    @click="editParagraph(item)"
                  >
                    <div class="card-status-bar" :style="{ background: getScoreColor(item.similarity) }"></div>
                    
                    <div class="card-content">
                      <div class="card-top">
                        <div class="meta-badges">
                          <span class="rank-badge">#{{ index + 1 }}</span>
                          <span class="score-pill">
                            <el-icon><Odometer /></el-icon>
                            {{ item.similarity?.toFixed(3) }}
                          </span>
                        </div>
                        <div class="doc-pill" :title="item?.document_name">
                          <el-icon><Document /></el-icon>
                          {{ item?.document_name }}
                        </div>
                      </div>
                      
                      <h4 class="card-heading" :title="item.title">{{ item.title || $t('common.noTitle') }}</h4>
                      <p class="card-text">{{ item.content }}</p>
                      
                      <div class="card-actions" v-if="item.trample_num || item.star_num">
                        <div class="action-item" v-if="item.star_num">
                           <AppIcon iconName="app-like-color" /> <span>{{ item.star_num }}</span>
                        </div>
                        <div class="action-item" v-if="item.trample_num">
                           <AppIcon iconName="app-oppose-color" /> <span>{{ item.trample_num }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div class="bottom-spacer"></div>
          </div> 
          </div>
      </el-scrollbar>
    </main>

    <footer class="gemini-footer">
      <div class="input-capsule" :class="{ 'focused': isInputFocused }">
        <el-input
          ref="quickInputRef"
          v-model="inputValue"
          type="textarea"
          :autosize="{ minRows: 1, maxRows: 8 }"
          :placeholder="$t('common.inputPlaceholder')"
          class="seamless-textarea"
          @focus="isInputFocused = true"
          @blur="isInputFocused = false"
          @keydown.enter="sendChatHandle($event)"
        />
        <div class="input-actions">
           <el-button 
            type="primary" 
            circle 
            class="send-btn"
            :disabled="isDisabledChart || loading"
            @click="sendChatHandle"
          >
            <el-icon :class="{ 'is-loading': loading }">
              <Loading v-if="loading" />
              <Position v-else />
            </el-icon>
          </el-button>
        </div>
      </div>
    </footer>

    <ParagraphDialog
      ref="ParagraphDialogRef"
      :title="title"
      @refresh="refresh"
      :apiType="apiType"
    />
  </div>
</template>

<script setup lang="ts">
import { nextTick, ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { cloneDeep } from 'lodash'
import { ElMessage } from 'element-plus'
import { ArrowLeft, UserFilled, Odometer, Document, Setting, Position, Loading, Check } from '@element-plus/icons-vue'
import ParagraphDialog from '@/views/paragraph/component/ParagraphDialog.vue'
import emptyImg from '@/assets/icon_g_hittest_empty.png'
import { t } from '@/locales'
import { loadSharedApi } from '@/utils/dynamics-api/shared-api'

const route = useRoute()
const router = useRouter()
const { params: { knowledgeId } } = route as any
const id = knowledgeId || route.params.knowledgeId

const apiType = computed(() => {
  if (route.path.includes('shared')) return 'systemShare'
  if (route.path.includes('resource-management')) return 'systemManage'
  return 'workspace'
})

const quickInputRef = ref()
const ParagraphDialogRef = ref()
const scrollRef = ref()
const loading = ref(false)
const paragraphDetail = ref<any[]>([])
const title = ref('')
const inputValue = ref('')
const isInputFocused = ref(false)
const formInline = ref({
  similarity: 0.6,
  top_number: 5,
  search_mode: 'embedding',
  max_paragraph_char_number: 5000,
})

const first = ref(true)
const cloneForm = ref<any>(cloneDeep(formInline.value))
const popoverVisible = ref(false)
const questionTitle = ref('')

const isDisabledChart = computed(() => !inputValue.value.trim())

function getScoreColor(score: number) {
  if (score >= 0.8) return '#34a853' // Green
  if (score >= 0.5) return '#fbbc04' // Yellow
  return '#ea4335' // Red
}

function selectMode(mode: string) {
  cloneForm.value.search_mode = mode
  if (mode === 'keywords') {
    cloneForm.value.similarity = 0
  } else {
    cloneForm.value.similarity = 0.6
  }
}

function saveSettings() {
  formInline.value = cloneDeep(cloneForm.value)
  popoverVisible.value = false
}

function editParagraph(row: any) {
  title.value = t('views.paragraph.paragraphDetail')
  ParagraphDialogRef.value.open(row)
}

function sendChatHandle(event?: any) {
  if (event) {
    if (!event.ctrlKey && !event.shiftKey && !event.altKey && !event.metaKey) {
      event.preventDefault()
      if (!isDisabledChart.value && !loading.value) {
        getHitTestList()
      }
      return
    }
    insertNewlineAtCursor(event)
  } else {
    if (!isDisabledChart.value && !loading.value) {
      getHitTestList()
    }
  }
}

const insertNewlineAtCursor = (event: any) => {
  const textarea = quickInputRef.value.$el.querySelector('.el-textarea__inner') as HTMLTextAreaElement
  const startPos = textarea.selectionStart
  const endPos = textarea.selectionEnd
  event.preventDefault()
  inputValue.value = inputValue.value.slice(0, startPos) + '\n' + inputValue.value.slice(endPos)
  nextTick(() => {
    textarea.setSelectionRange(startPos + 1, startPos + 1)
  })
}

function getHitTestList() {
  if (!id || id === 'undefined') {
    ElMessage.error(t('common.error'))
    return
  }
  
  const obj = {
    query_text: inputValue.value,
    ...formInline.value,
  }
  
  loading.value = true
  loadSharedApi({ type: 'knowledge', systemType: apiType.value })
    .putKnowledgeHitTest(id, obj, loading)
    .then((res: any) => {
      let results = []
      if (res.data && res.data.results && Array.isArray(res.data.results)) {
        results = res.data.results
      } else if (res.data && Array.isArray(res.data)) {
        results = res.data
      }
      paragraphDetail.value = safeArraySort(results, 'comprehensive_score', true)
      
      questionTitle.value = inputValue.value
      inputValue.value = ''
      first.value = false
      
      // 可以在这里添加滚动到底部的逻辑
    })
    .catch((error: any) => {
      console.error(error)
    })
    .finally(() => {
      loading.value = false
    })
}

function refresh(data: any) {
  if (data) {
    const obj = paragraphDetail.value.find((v) => v.id === data.id)
    if (obj) {
      obj.content = data.content
      obj.title = data.title
    }
  } else {
    paragraphDetail.value = []
    getHitTestList()
  }
}

function safeArraySort(list: any[], property: string, desc: boolean = false) {
  try {
    if (!Array.isArray(list) || list.length === 0) return []
    const key = list[0].hasOwnProperty(property) ? property : 
               list[0].hasOwnProperty('similarity') ? 'similarity' : null
    if(!key) return list

    return list.sort((a: any, b: any) => {
      const aVal = a[key] || 0
      const bVal = b[key] || 0
      return desc ? bVal - aVal : aVal - bVal
    })
  } catch (error) {
    return list
  }
}

function goBack() {
  const { knowledgeId, folderId } = route.params
  if (knowledgeId && folderId) {
    router.push(`/knowledge/${knowledgeId}/${folderId}/document`)
  } else {
    router.push('/knowledge')
  }
}
</script>

<style lang="scss" scoped>
// --- Design System Variables ---
$g-bg-main: #f0f2f5;      // 整体背景灰
$g-surface: #ffffff;      // 白底
$g-primary: #0b57d0;      // Google Blue
$g-primary-hover: #0842a0;
$g-text-primary: #1f1f1f;
$g-text-secondary: #444746;
$g-border-radius-xl: 24px;
$g-border-radius-m: 16px;
// 纸张阴影
$shadow-paper: 0 1px 3px 0 rgba(60,64,67,.05), 0 4px 8px 3px rgba(60,64,67,.05);
// 输入框悬浮阴影
$shadow-float: 0 6px 16px rgba(0,0,0,0.08), 0 2px 4px rgba(0,0,0,0.04);

.gemini-layout {
  background-color: $g-bg-main;
  height: 100%;
  display: flex;
  flex-direction: column;
  position: relative;
  font-family: 'Google Sans', 'Roboto', sans-serif;
  overflow: hidden;
}

/* --- 1. Header --- */
.gemini-header {
  padding: 16px 32px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  z-index: 10;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;

    .nav-btn {
      color: $g-text-secondary;
      &:hover { background: rgba(0,0,0,0.05); color: $g-text-primary; }
    }

    .title-group {
      display: flex;
      flex-direction: column;
      
      .main-title {
        font-size: 20px;
        font-weight: 500;
        color: $g-text-primary;
        margin: 0;
        line-height: 1.2;
      }
      .sub-badge {
        font-size: 12px;
        color: $g-text-secondary;
        opacity: 0.8;
      }
    }
  }
  
  .setting-trigger {
    font-weight: 500;
  }
}

/* --- 2. Main Content & Paper --- */
.gemini-main {
  flex: 1;
  overflow: hidden;
  position: relative;
  
  .scroll-inner {
    max-width: 1000px;
    margin: 0 auto;
    padding: 0 24px; // 左右留白
    display: flex;
    flex-direction: column;
    min-height: 100%;
  }

  // ✨ 白底底页 (The Paper)
  .chat-paper {
    background: $g-surface;
    border-radius: $g-border-radius-xl;
    box-shadow: $shadow-paper;
    // 最小高度：确保看起来像一张完整的纸，减去Header和Margin
    min-height: calc(100vh - 140px); 
    padding: 40px 48px;
    position: relative;
    margin-top: 8px;
    margin-bottom: 24px; // 底部留一点缝隙
  }
  
  .bottom-spacer {
    // ⚠️ 关键：足够的高度，防止内容被悬浮输入框遮挡
    height: 160px; 
  }
}

/* --- Welcome State --- */
.welcome-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding-top: 8vh;
  text-align: center;
  
  .brand-logo {
    width: 200px;
    height: 200px;
    margin-bottom: 24px;
    opacity: 0.9;
    img { width: 100%; height: 100%; object-fit: contain; }
  }
  
  h2 {
    font-size: 24px;
    font-weight: 400;
    color: #8e918f;
    margin: 0;
  }
}

/* --- Conversation Stream --- */
.conversation-stream {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.user-query-block {
  display: flex;
  gap: 16px;
  
  .user-avatar {
    background-color: $g-primary;
    color: #fff;
  }
  
  .query-bubble {
    background: #f0f4f9; // 提问气泡稍微带点灰，区别于白底
    padding: 16px 24px;
    border-radius: 4px 24px 24px 24px;
    font-size: 16px;
    line-height: 1.6;
    color: $g-text-primary;
    max-width: 80%;
  }
}

.results-container {
  .results-header {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 16px;
    font-size: 14px;
    font-weight: 500;
    color: $g-text-secondary;
    padding-left: 4px;
  }
  
  .cards-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 16px;
    
    // ⚠️ 在白底上，卡片需要微调
    .gemini-card {
      background: #f8f9fa; // 浅灰背景
      border-radius: $g-border-radius-m;
      overflow: hidden;
      cursor: pointer;
      transition: all 0.2s ease;
      border: 1px solid transparent;
      display: flex;
      flex-direction: column;
      
      &:hover {
        background: #fff; // 悬停变白
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        transform: translateY(-2px);
      }
      
      &.disabled {
        opacity: 0.6;
        filter: grayscale(0.8);
      }

      .card-status-bar {
        height: 4px;
        width: 100%;
      }

      .card-content {
        padding: 20px;
        display: flex;
        flex-direction: column;
        height: 100%;
      }

      .card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
        
        .meta-badges {
          display: flex;
          gap: 8px;
        }
        
        .rank-badge {
          background: rgba(0,0,0,0.06);
          color: $g-text-secondary;
          padding: 2px 8px;
          border-radius: 4px;
          font-size: 11px;
          font-weight: 700;
        }
        
        .score-pill {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 12px;
          font-weight: 600;
          color: $g-primary;
          background: rgba(11, 87, 208, 0.08);
          padding: 2px 8px;
          border-radius: 12px;
        }

        .doc-pill {
          font-size: 12px;
          color: $g-text-secondary;
          display: flex;
          align-items: center;
          gap: 4px;
          max-width: 40%;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
      }

      .card-heading {
        margin: 0 0 8px 0;
        font-size: 16px;
        font-weight: 600;
        color: $g-text-primary;
        line-height: 1.4;
      }

      .card-text {
        font-size: 14px;
        color: $g-text-secondary;
        line-height: 1.6;
        margin: 0;
        display: -webkit-box;
        -webkit-line-clamp: 4;
        -webkit-box-orient: vertical;
        overflow: hidden;
        flex: 1;
      }
      
      .card-actions {
        margin-top: 16px;
        padding-top: 12px;
        border-top: 1px solid rgba(0,0,0,0.05);
        display: flex;
        gap: 16px;
        font-size: 12px;
        .action-item {
          display: flex; align-items: center; gap: 4px; color: $g-text-secondary;
        }
      }
    }
  }
}

/* --- 3. Footer Floating Input --- */
.gemini-footer {
  position: absolute;
  bottom: 0;
  left: 0;
  width: 100%;
  
  // ✨ 上移核心：Padding把内容顶上去
  padding: 0 24px 88px 24px;
  
  display: flex;
  flex-direction: column;
  align-items: center;
  
  // 渐变遮罩：使用背景色做渐变，确保底部平滑
  background: linear-gradient(to top, $g-bg-main 40%, rgba($g-bg-main, 0.8) 75%, rgba($g-bg-main, 0) 100%);
  z-index: 20;

  .input-capsule {
    width: 100%;
    max-width: 800px;
    background: #ffffff;
    border-radius: 28px;
    padding: 10px 10px 10px 24px;
    display: flex;
    align-items: flex-end;
    
    // 悬浮阴影
    box-shadow: $shadow-float;
    
    transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
    border: 1px solid rgba(0,0,0,0.05);

    &.focused {
      box-shadow: 0 8px 24px rgba(0,0,0,0.12);
      border-color: rgba(11, 87, 208, 0.2);
      transform: translateY(-2px);
    }
    
    .seamless-textarea {
      flex: 1;
      :deep(.el-textarea__inner) {
        box-shadow: none !important;
        background: transparent;
        padding: 10px 0;
        border: none;
        resize: none;
        font-size: 16px;
        color: $g-text-primary;
        &::placeholder { color: #8e918f; }
      }
    }
    
    .input-actions {
      padding-left: 8px;
      padding-bottom: 4px;
      .send-btn {
        width: 40px; height: 40px;
        font-size: 20px;
        background: $g-primary;
        border: none;
        &:hover { background: $g-primary-hover; }
        &:disabled { background: #e3e3e3; color: #fff; }
      }
    }
  }
}

/* --- Popover Styling --- */
.setting-panel {
  padding: 8px;
  
  .panel-section {
    margin-bottom: 24px;
    .section-label {
      font-size: 14px;
      font-weight: 600;
      color: $g-text-primary;
      margin-bottom: 12px;
    }
  }

  .mode-grid {
    display: grid;
    gap: 8px;
    
    .mode-item {
      display: grid;
      grid-template-areas: "name icon" "desc desc";
      grid-template-columns: 1fr auto;
      padding: 12px 16px;
      border-radius: 12px;
      background: #f8f9fa;
      border: 1px solid transparent;
      cursor: pointer;
      transition: all 0.2s;
      
      &:hover { background: #e8f0fe; }
      &.active {
        background: #e8f0fe;
        border-color: $g-primary;
        .mode-name { color: $g-primary; }
        .check-icon { color: $g-primary; }
      }
      
      .mode-name { grid-area: name; font-weight: 500; font-size: 14px; margin-bottom: 4px; }
      .check-icon { grid-area: icon; }
      .mode-desc { grid-area: desc; font-size: 12px; color: $g-text-secondary; line-height: 1.3; }
    }
  }
  
  .slider-group {
    background: #f8f9fa;
    border-radius: 12px;
    padding: 16px;
  }

  .slider-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    &:last-child { margin-bottom: 0; }
    
    .label { font-size: 13px; color: $g-text-secondary; }
    .slider-control {
      flex: 1;
      max-width: 60%;
      display: flex;
      align-items: center;
      gap: 12px;
      .el-slider { flex: 1; }
      .value-text { font-size: 13px; font-weight: 600; min-width: 24px; text-align: right; }
    }
  }
  
  .panel-actions {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 16px;
  }
}

// Global transitions
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: opacity 0.4s ease, transform 0.4s ease;
}
.fade-slide-enter-from,
.fade-slide-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

// Overrides
:deep(.el-input-number.minimal-input) {
  width: 100px;
  .el-input__wrapper {
    box-shadow: none;
    background: #fff;
    border-radius: 8px;
    border: 1px solid #e0e0e0;
  }
  .el-input-number__decrease, .el-input-number__increase {
    background: transparent;
    border: none;
  }
}

// Mobile Adaptation
@media (max-width: 768px) {
  .gemini-main .chat-paper {
    padding: 20px;
    border-radius: 16px;
    margin-top: 0;
  }
  .gemini-footer {
    padding-bottom: 24px; // 移动端可以稍微低一点
  }
}
</style>