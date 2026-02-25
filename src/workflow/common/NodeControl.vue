<template>
  <div class="gemini-control-bar">
    <el-button link @click="zoomOut" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.zoomOut')"
        placement="top"
      >
        <el-icon :size="18"><ZoomOut /></el-icon>
      </el-tooltip>
    </el-button>
    <el-button link @click="zoomIn" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.zoomIn')"
        placement="top"
      >
        <el-icon :size="18"><ZoomIn /></el-icon>
      </el-tooltip>
    </el-button>
    <div class="separator"></div>
    <el-button link @click="fitView" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.fitView')"
        placement="top"
      >
        <AppIcon iconName="app-fitview" style="font-size: 18px"></AppIcon>
      </el-tooltip>
    </el-button>
    
    <el-button link @click="layout" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.beautify')"
        placement="top"
      >
        <AppIcon style="font-size: 18px" iconName="app-beautify"></AppIcon>
      </el-tooltip>
    </el-button>
    
    <div class="separator"></div>
    
    <el-button link @click="retract" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.retract')"
        placement="top"
      >
        <AppIcon style="font-size: 18px" iconName="app-retract"></AppIcon>
      </el-tooltip>
    </el-button>
    <el-button link @click="extend" class="control-btn">
      <el-tooltip
        effect="dark"
        :content="$t('views.applicationWorkflow.control.extend')"
        placement="top"
      >
        <AppIcon style="font-size: 18px" iconName="app-extend"></AppIcon>
      </el-tooltip>
    </el-button>
  </div>
</template>

<script setup lang="ts">
const props = defineProps({
  lf: Object || String || null
})

function zoomIn() {
  props.lf?.zoom(true, [0, 0])
}
function zoomOut() {
  props.lf?.zoom(false, [0, 0])
}
function fitView() {
  props.lf?.resetZoom()
  props.lf?.resetTranslate()
  props.lf?.fitView()
}
const layout = () => {
  props.lf?.extension.dagre.layout()
}
const retract = () => {
  props.lf?.graphModel.nodes.forEach((element: any) => {
    element.properties.showNode = false
  })
}
const extend = () => {
  props.lf?.graphModel.nodes.forEach((element: any) => {
    element.properties.showNode = true
  })
}
</script>
<style scoped lang="scss">
.gemini-control-bar {
  display: flex;
  align-items: center;
  background: #ffffff;
  padding: 6px 12px;
  border-radius: 100px; /* 胶囊形状 */
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08), 0 1px 4px rgba(0,0,0,0.05);
  border: 1px solid rgba(0,0,0,0.05);
  transition: box-shadow 0.3s;

  &:hover {
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.12), 0 2px 8px rgba(0,0,0,0.05);
  }
}

.control-btn {
  color: #5f6368;
  border-radius: 50%;
  width: 36px;
  height: 36px;
  margin: 0 2px;
  
  &:hover {
    color: #1a73e8;
    background-color: #f1f3f4;
  }
}
.separator {
  width: 1px;
  height: 20px;
  background-color: #dadce0;
  margin: 0 8px;
}
</style>