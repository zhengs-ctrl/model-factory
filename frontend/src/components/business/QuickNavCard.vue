<template>
  <div class="quick-nav-card" @click="handleClick">
    <div class="card-icon" :style="{ color: color, backgroundColor: `${color}15` }">
      <el-icon size="32">
        <component :is="icon" />
      </el-icon>
    </div>
    <div class="card-content">
      <h3 class="card-title">{{ title }}</h3>
      <p class="card-description">{{ description }}</p>
    </div>
    <div class="card-arrow">
      <el-icon>
        <ArrowRight />
      </el-icon>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight } from '@element-plus/icons-vue'
import { shouldIgnoreContainerClick } from '@/utils/interaction'

interface Props {
  title: string
  description: string
  icon: string
  color: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  click: []
}>()

const handleClick = (event: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  emit('click')
}
</script>

<style scoped>
.quick-nav-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid rgba(0, 212, 255, 0.1);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.quick-nav-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 20px rgba(0, 212, 255, 0.2);
  border-color: rgba(0, 212, 255, 0.3);
}

.quick-nav-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.05), transparent);
  transition: left 0.5s ease;
}

.quick-nav-card:hover::before {
  left: 100%;
}

.card-icon {
  width: 64px;
  height: 64px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.card-icon :deep(.el-icon) {
  color: inherit;
}

.card-content {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
  margin: 0 0 4px 0;
}

.card-description {
  font-size: 14px;
  color: #909399;
  margin: 0;
  line-height: 1.4;
}

.card-arrow {
  color: #00d4ff;
  transition: transform 0.3s ease;
}

.quick-nav-card:hover .card-arrow {
  transform: translateX(4px);
}

.card-arrow :deep(.el-icon) {
  font-size: 20px;
}
</style>
