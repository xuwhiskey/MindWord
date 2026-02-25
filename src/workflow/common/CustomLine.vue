<template>
  <div class="custom-edge cursor" @mouseup.stop @click.stop v-show="props.model.isHovered">
    <div class="edge-actions">
      <svg
        @click="deleteEdge"
        width="24"
        height="24"
        viewBox="0 0 24 24"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        class="delete-icon"
      >
        <circle cx="12" cy="12" r="11" fill="#1A73E8" />
        <path
          d="M8 8L16 16M16 8L8 16"
          stroke="white"
          stroke-width="2"
          stroke-linecap="round"
        />
      </svg>
    </div>
  </div>
</template>
<script setup lang="ts">
const props = defineProps<{ model: any }>()
const deleteEdge = () => {
  props.model.graphModel.deleteEdgeById(props.model.id)
}
</script>

<style lang="scss">
.custom-edge {
  z-index: 100000;
  position: absolute;
  pointer-events: all;
  display: flex;
  align-items: center;
  justify-content: center;
}

.edge-actions {
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.15));
  transition: transform 0.2s cubic-bezier(0.2, 0, 0, 1);
  
  &:hover {
    transform: scale(1.1);
  }
  
  .delete-icon {
    cursor: pointer;
  }
}
</style>