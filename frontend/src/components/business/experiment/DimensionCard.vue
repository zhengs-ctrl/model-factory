<template>
  <div class="dimension-card">
    <div class="dimension-card__header">
      <div class="dimension-card__title">
        <el-icon :size="20" :color="iconColor">
          <component :is="icon" />
        </el-icon>
        <span>{{ title }}</span>
      </div>
      <div class="dimension-card__metric">
        <span class="metric-value">{{ value }}</span>
        <span v-if="unit" class="metric-unit">{{ unit }}</span>
      </div>
    </div>

    <div class="dimension-card__progress">
      <div class="progress-bar">
        <div
          class="progress-fill"
          :style="{
            width: progressPercentage + '%',
            backgroundColor: progressColor,
          }"
        ></div>
      </div>
      <div class="progress-label">{{ progressPercentage }}%</div>
    </div>

    <div class="dimension-card__details">
      <div v-if="showComparison" class="comparison-item">
        <span class="comparison-label">相比Baseline:</span>
        <DiffHighlight
          :value="delta"
          variant="percentage"
          size="small"
          :show-prefix="true"
          prefix="变化"
        />
      </div>
      <div v-if="trend" class="trend-item">
        <span class="trend-label">趋势:</span>
        <el-icon
          :size="16"
          :color="trendColor"
          class="trend-icon"
        >
          <component :is="trendIcon" />
        </el-icon>
      </div>
    </div>

    <div class="dimension-card__summary">
      <span class="summary-text">{{ summary }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { TrendCharts, Operation, DataLine } from '@element-plus/icons-vue'
import DiffHighlight from '@/components/common/DiffHighlight.vue'

type Dimension = 'accuracy' | 'resource' | 'deployment'

interface Props {
  dimension: Dimension
  value: number
  maxValue?: number
  unit?: string
  delta?: number
  trend?: 'up' | 'down' | 'stable'
  summary?: string
  showComparison?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  maxValue: 100,
  unit: '',
  showComparison: false,
})

const dimensionIcons = {
  accuracy: TrendCharts,
  resource: Operation,
  deployment: DataLine,
}

const dimensionColors = {
  accuracy: '#00d4ff',
  resource: '#67C23A',
  deployment: '#E6A23C',
}

const icon = computed(() => dimensionIcons[props.dimension])
const iconColor = computed(() => dimensionColors[props.dimension])

const progressPercentage = computed(() => {
  return Math.min((props.value / props.maxValue) * 100, 100)
})

const progressColor = computed(() => {
  const percentage = progressPercentage.value
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 60) return '#E6A23C'
  return '#00d4ff'
})

const trendIcon = computed(() => {
  switch (props.trend) {
    case 'up':
      return 'ArrowUp'
    case 'down':
      return 'ArrowDown'
    default:
      return 'Minus'
  }
})

const trendColor = computed(() => {
  switch (props.trend) {
    case 'up':
      return '#67C23A'
    case 'down':
      return '#F56C6C'
    default:
      return '#909399'
  }
})
</script>

<style scoped>
.dimension-card {
  background: #151c24;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  padding: 20px;
  transition: all 0.3s ease;
}

.dimension-card:hover {
  border-color: #00d4ff;
  box-shadow: 0 4px 12px rgba(0, 212, 255, 0.15);
  transform: translateY(-2px);
}

.dimension-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.dimension-card__title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #e4e7ed;
}

.dimension-card__metric {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.metric-value {
  font-size: 24px;
  font-weight: 600;
  color: #e4e7ed;
}

.metric-unit {
  font-size: 14px;
  color: #a8abb2;
}

.dimension-card__progress {
  margin-bottom: 16px;
}

.progress-bar {
  width: 100%;
  height: 8px;
  background: #1b2530;
  border-radius: 4px;
  overflow: hidden;
  position: relative;
}

.progress-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.8s ease;
}

.progress-label {
  font-size: 12px;
  color: #a8abb2;
  margin-top: 4px;
  text-align: right;
}

.dimension-card__details {
  margin-bottom: 12px;
}

.comparison-item,
.trend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.comparison-label,
.trend-label {
  color: #a8abb2;
}

.dimension-card__summary {
  padding-top: 12px;
  border-top: 1px solid #2c3e50;
}

.summary-text {
  font-size: 12px;
  color: #7f8c8d;
  line-height: 1.4;
}

.trend-icon {
  transition: transform 0.3s ease;
}

.trend-icon:hover {
  transform: scale(1.1);
}
</style>