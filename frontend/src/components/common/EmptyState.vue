<template>
  <div class="empty-state">
    <div class="empty-state__icon">
      <slot name="icon">
        <el-icon :size="iconSize" color="#a8abb2">
          <component :is="defaultIcon" />
        </el-icon>
      </slot>
    </div>

    <div class="empty-state__title">
      {{ title }}
    </div>

    <div v-if="description" class="empty-state__description">
      {{ description }}
    </div>

    <div v-if="$slots.action" class="empty-state__action">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Box, Document, Folder, DataLine, Warning } from '@element-plus/icons-vue'

interface Props {
  title: string
  description?: string
  iconSize?: number
  type?: 'default' | 'data' | 'project' | 'dataset' | 'error'
}

const props = withDefaults(defineProps<Props>(), {
  iconSize: 64,
  type: 'default',
})

const defaultIcon = computed(() => {
  const iconMap = {
    default: Box,
    data: DataLine,
    project: Folder,
    dataset: Document,
    error: Warning,
  }
  return iconMap[props.type]
})
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.empty-state__icon {
  margin-bottom: 20px;
  opacity: 0.5;
}

.empty-state__title {
  font-size: 16px;
  font-weight: 500;
  color: #e4e7ed;
  margin-bottom: 12px;
}

.empty-state__description {
  font-size: 14px;
  color: #a8abb2;
  line-height: 1.6;
  max-width: 400px;
  margin-bottom: 24px;
}

.empty-state__action {
  display: flex;
  align-items: center;
  gap: 12px;
}
</style>
