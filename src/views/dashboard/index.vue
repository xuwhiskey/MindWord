<template>
  <div class="dashboard-container gemini-dashboard">
    <div class="dashboard-header">
      <div class="header-content">
        <h2 class="welcome-title" :class="timeInfo.colorClass">
          <span class="greeting">{{ timeInfo.text }}，</span>
          <span class="username">管理员</span>
        </h2>
        <p class="welcome-sub">准备好构建下一个智能应用了吗？</p>
      </div>
      <div class="header-date">
        {{ currentDate }}
      </div>
    </div>
    
    <div class="modules-grid">
      <div class="gemini-card app-card" @click="goToModule('/application')">
        <div class="card-top">
          <div class="icon-skin blue-skin">
            <el-icon><Document /></el-icon>
          </div>
          <div class="arrow-icon">
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
        <div class="card-middle">
          <div class="stat-value blue-text">{{ statistics.application_count || 0 }}</div>
          <div class="stat-label">个应用已创建</div>
        </div>
        <div class="card-bottom">
          <h3 class="card-name">应用管理</h3>
          <p class="card-desc">构建简单应用与工作流</p>
        </div>
      </div>

      <div class="gemini-card knowledge-card" @click="goToModule('/knowledge')">
        <div class="card-top">
          <div class="icon-skin green-skin">
            <el-icon><Files /></el-icon>
          </div>
          <div class="arrow-icon">
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
        <div class="card-middle">
          <div class="stat-value green-text">{{ statistics.knowledge_count || 0 }}</div>
          <div class="stat-label">个知识库</div>
        </div>
        <div class="card-bottom">
          <h3 class="card-name">知识库</h3>
          <p class="card-desc">上传文档与数据分段</p>
        </div>
      </div>

      <div class="gemini-card tool-card" @click="goToModule('/tool')">
        <div class="card-top">
          <div class="icon-skin orange-skin">
            <el-icon><Setting /></el-icon>
          </div>
          <div class="arrow-icon">
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
        <div class="card-middle">
          <div class="stat-value orange-text">{{ statistics.tool_count || 0 }}</div>
          <div class="stat-label">个扩展工具</div>
        </div>
        <div class="card-bottom">
          <h3 class="card-name">插件工具</h3>
          <p class="card-desc">扩展 AI 的能力边界</p>
        </div>
      </div>

      <div class="gemini-card model-card" @click="goToModule('/model')">
        <div class="card-top">
          <div class="icon-skin purple-skin">
            <el-icon><Connection /></el-icon>
          </div>
          <div class="arrow-icon">
            <el-icon><ArrowRight /></el-icon>
          </div>
        </div>
        <div class="card-middle">
          <div class="stat-value purple-text">{{ statistics.model_count || 0 }}</div>
          <div class="stat-label">个模型接入</div>
        </div>
        <div class="card-bottom">
          <h3 class="card-name">模型中心</h3>
          <p class="card-desc">管理 LLM 与推理配置</p>
        </div>
      </div>
    </div>

    <div class="quick-actions-section">
      <h3 class="section-title">快速开始</h3>
      <div class="actions-wrapper">
        <div class="action-pill primary" @click="goToModule('/application')">
          <div class="icon-box"><el-icon><Plus /></el-icon></div>
          <span>新建应用</span>
        </div>
        <div class="action-pill secondary" @click="goToModule('/knowledge')">
          <div class="icon-box"><el-icon><Upload /></el-icon></div>
          <span>上传文档</span>
        </div>
        <div class="action-pill secondary" @click="goToModule('/tool')">
          <div class="icon-box"><el-icon><Setting /></el-icon></div>
          <span>创建工具</span>
        </div>
        <div class="action-pill secondary" @click="goToModule('/model')">
          <div class="icon-box"><el-icon><Connection /></el-icon></div>
          <span>添加模型</span>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { 
  Plus, 
  Upload, 
  Setting, 
  Connection, 
  Document, 
  Files,
  ArrowRight
} from '@element-plus/icons-vue'
import { get } from '@/request/index'
import dayjs from 'dayjs'

const router = useRouter()

// 动态问候语逻辑
const timeInfo = computed(() => {
  const hour = dayjs().hour()
  if (hour >= 5 && hour < 9) {
    return { text: '早上好', colorClass: 'color-morning' }      // 蓝
  } else if (hour >= 9 && hour < 12) {
    return { text: '上午好', colorClass: 'color-late-morning' } // 金黄(加深，确保白底可见)
  } else if (hour >= 12 && hour < 14) {
    return { text: '中午好', colorClass: 'color-noon' }         // 红
  } else if (hour >= 14 && hour < 18) {
    return { text: '下午好', colorClass: 'color-afternoon' }    // 橙
  } else if (hour >= 18 && hour < 22) {
    return { text: '晚上好', colorClass: 'color-evening' }      // 灰
  } else {
    return { text: '夜深了', colorClass: 'color-night' }        // 黑
  }
})

// 日期显示
const currentDate = computed(() => {
  return dayjs().format('YYYY年MM月DD日 dddd')
})

// 统计数据
const statistics = ref({
  application_count: 0,
  knowledge_count: 0,
  tool_count: 0,
  model_count: 0,
  document_count: 0,
  chat_count: 0,
  recent_activities: [],
  system_status: {}
})

// 获取统计数据
const loadStatistics = async () => {
  try {
    const result = await get('/dashboard/statistics')
    if (result.code === 200) {
      statistics.value = result.data
    }
  } catch (error) {
    console.error('获取统计数据失败:', error)
  }
}

// 跳转到模块
const goToModule = (path: string) => {
  router.push(path)
}

onMounted(() => {
  loadStatistics()
})
</script>

<style lang="scss" scoped>
// 变量定义
$bg-color: #F8F9FA;
$card-bg: #FFFFFF;
$text-main: #1F2329;
$text-sub: #646A73;
$primary-blue: #3370FF;
$radius-lg: 24px;
$radius-md: 16px;
$shadow-sm: 0 4px 12px rgba(0, 0, 0, 0.03);
$shadow-hover: 0 12px 32px rgba(0, 0, 0, 0.08);

.gemini-dashboard {
  padding: 32px 40px;
  background-color: $bg-color;
  min-height: 100%;
  box-sizing: border-box;
  font-family: 'Inter', -apple-system, sans-serif;
}

// 头部区域
.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 32px;
  
  .header-content {
    .welcome-title {
      font-size: 32px; // 略微放大，增强视觉感
      font-weight: 800;
      margin: 0 0 8px 0;
      letter-spacing: -1px;

      // 灵动流光核心逻辑
      background-size: 200% auto;
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      animation: fluid-gradient 4s linear infinite;
      transition: all 0.5s ease;
      display: inline-block;
      
      // 1. 早上：明亮蓝
      &.color-morning {
        background-image: linear-gradient(120deg, #0052D4 0%, #4364F7 25%, #6FB1FC 50%, #4364F7 75%, #0052D4 100%);
      }
      // 2. 上午：金黄色（使用琥珀色渐变防止看不清）
      &.color-late-morning {
        background-image: linear-gradient(120deg, #f5af19 0%, #f12711 25%, #f5af19 50%, #f12711 75%, #f5af19 100%);
      }
      // 3. 中午：活力红
      &.color-noon {
        background-image: linear-gradient(120deg, #eb3349 0%, #f45c43 25%, #eb3349 50%, #f45c43 75%, #eb3349 100%);
      }
      // 4. 下午：暖橙色
      &.color-afternoon {
        background-image: linear-gradient(120deg, #f09819 0%, #edde5d 25%, #f09819 50%, #edde5d 75%, #f09819 100%);
      }
      // 5. 晚上：沉稳灰蓝
      &.color-evening {
        background-image: linear-gradient(120deg, #485563 0%, #29323c 25%, #485563 50%, #29323c 75%, #485563 100%);
      }
      // 6. 深夜：极夜黑
      &.color-night {
        background-image: linear-gradient(120deg, #0f2027 0%, #203a43 25%, #2c5364 50%, #203a43 75%, #0f2027 100%);
      }
    }
    .welcome-sub {
      font-size: 15px;
      color: $text-sub;
      margin: 0;
    }
  }
  
  .header-date {
    font-size: 14px;
    font-weight: 500;
    color: #8F959E;
    background: #FFFFFF;
    padding: 8px 16px;
    border-radius: 20px;
    box-shadow: $shadow-sm;
  }
}

// 灵动流光动画定义
@keyframes fluid-gradient {
  0% { background-position: 0% center; }
  100% { background-position: 200% center; }
}

// 模块 Grid
.modules-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
  margin-bottom: 40px;
  
  @media (max-width: 1200px) {
    grid-template-columns: repeat(2, 1fr);
  }
  @media (max-width: 768px) {
    grid-template-columns: 1fr;
  }
}

// 卡片样式
.gemini-card {
  background: $card-bg;
  border-radius: $radius-lg;
  padding: 24px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 220px;
  cursor: pointer;
  border: 1px solid rgba(0,0,0,0.02);
  box-shadow: $shadow-sm;
  transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1);
  position: relative;
  overflow: hidden;
  
  &:hover {
    transform: translateY(-6px);
    box-shadow: $shadow-hover;
    
    .arrow-icon {
      opacity: 1;
      transform: translateX(0);
    }
  }

  // 顶部图标区
  .card-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    
    .icon-skin {
      width: 48px;
      height: 48px;
      border-radius: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 24px;
      transition: transform 0.3s;
      
      &.blue-skin { background: linear-gradient(135deg, #E0EAFF 0%, #F0F4FF 100%); color: #3370FF; }
      &.green-skin { background: linear-gradient(135deg, #E8F5E9 0%, #F1F8E9 100%); color: #4CAF50; }
      &.orange-skin { background: linear-gradient(135deg, #FFF3E0 0%, #FFF8E1 100%); color: #FF9800; }
      &.purple-skin { background: linear-gradient(135deg, #F3E5F5 0%, #FCE4EC 100%); color: #9C27B0; }
    }
    
    .arrow-icon {
      width: 32px;
      height: 32px;
      border-radius: 50%;
      background: #F2F3F5;
      display: flex;
      align-items: center;
      justify-content: center;
      color: $text-main;
      opacity: 0;
      transform: translateX(-10px);
      transition: all 0.3s ease;
    }
  }

  // 中间数据区
  .card-middle {
    margin-top: auto;
    margin-bottom: 12px;
    
    .stat-value {
      font-size: 36px;
      font-weight: 700;
      line-height: 1.1;
      margin-bottom: 4px;
      
      &.blue-text { color: #3370FF; }
      &.green-text { color: #4CAF50; }
      &.orange-text { color: #FF9800; }
      &.purple-text { color: #9C27B0; }
    }
    
    .stat-label {
      font-size: 13px;
      color: #8F959E;
      font-weight: 500;
    }
  }

  // 底部描述区
  .card-bottom {
    border-top: 1px solid #F5F6F7;
    padding-top: 12px;
    
    .card-name {
      font-size: 16px;
      font-weight: 600;
      color: $text-main;
      margin: 0 0 4px 0;
    }
    .card-desc {
      font-size: 13px;
      color: $text-sub;
      margin: 0;
    }
  }
}

// 快速操作区
.quick-actions-section {
  .section-title {
    font-size: 18px;
    font-weight: 600;
    color: $text-main;
    margin-bottom: 20px;
  }
  
  .actions-wrapper {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
    
    .action-pill {
      display: flex;
      align-items: center;
      padding: 10px 24px 10px 16px;
      border-radius: 100px;
      cursor: pointer;
      transition: all 0.3s ease;
      font-weight: 600;
      font-size: 14px;
      user-select: none;
      
      .icon-box {
        width: 32px;
        height: 32px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-right: 12px;
        font-size: 16px;
      }
      
      &.primary {
        background: $text-main;
        color: #fff;
        box-shadow: 0 4px 12px rgba(31, 35, 41, 0.2);
        
        .icon-box {
          background: rgba(255,255,255,0.2);
        }
        
        &:hover {
          transform: translateY(-2px);
          background: lighten($text-main, 10%);
        }
      }
      &.secondary {
        background: #FFFFFF;
        color: $text-main;
        border: 1px solid rgba(0,0,0,0.05);
        box-shadow: 0 2px 8px rgba(0,0,0,0.02);
        
        .icon-box {
          background: #F5F6F7;
          color: $text-sub;
        }    
        &:hover {
          transform: translateY(-2px);
          background: #FFFFFF;
          box-shadow: 0 4px 12px rgba(0,0,0,0.08);
          
          .icon-box {
            background: #E0EAFF;
            color: $primary-blue;
          }
        }
      }
    }
  }
}
</style>