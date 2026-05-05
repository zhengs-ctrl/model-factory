<template>
  <div class="quick-nav-card" @click="handleClick">
    <div class="quick-nav-card__icon" :style="{ backgroundColor: iconBg }">
      <el-icon :size="24" :color="iconColor">
        <component :is="icon" />
      </el-icon>
    </div>
    <div class="quick-nav-card__content">
      <div class="quick-nav-card__title">{{ title }}</div>
      <div class="quick-nav-card__subtitle">{{ subtitle }}</div>
    </div>
    <el-icon class="quick-nav-card__arrow" :size="16" color="#a8abb2">
      <ArrowRight />
    </el-icon>
  </div>
</template>

<script setup lang="ts">
import { ArrowRight } from '@element-plus/icons-vue'
import { shouldIgnoreContainerClick } from '@/utils/interaction'

interface Props {
  title: string
  subtitle: string
  icon: any
  iconColor: string
  iconBg: string
  route: string
}

const props = defineProps<Props>()

const emit = defineEmits<{
  click: [route: string]
}>()

const handleClick = (event: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  emit('click', props.route)
}
</script>

<style scoped>
.quick-nav-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: #151c24;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.quick-nav-card:hover {
  border-color: #00d4ff;
  background: #1b2530;
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(0, 212, 255, 0.15);
}

.quick-nav-card__icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.quick-nav-card__content {
  flex: 1;
}

.quick-nav-card__title {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
  margin-bottom: 4px;
}

.quick-nav-card__subtitle {
  font-size: 13px;
  color: #a8abb2;
}

.quick-nav-card__arrow {
  flex-shrink: 0;
  transition: transform 0.3s ease;
}

.quick-nav-card:hover .quick-nav-card__arrow {
  transform: translateX(4px);
  color: #00d4ff;
}
</style>
