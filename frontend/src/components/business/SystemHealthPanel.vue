<template>
  <div class="system-health-panel">
    <div class="panel-header">
      <h3 class="panel-title">{{ title }}</h3>
      <el-tag :type="getStatusType(health)" size="small">
        {{ getStatusText(health) }}
      </el-tag>
    </div>
    
    <div class="panel-content">
      <!-- 健康度圆环图 -->
      <div class="health-chart">
        <el-progress
          type="circle"
          :percentage="health"
          :color="getProgressColor(health)"
          :width="120"
          :stroke-width="8"
        >
          <template #default>
            <span class="health-text">{{ health }}%</span>
          </template>
        </el-progress>
      </div>
      
      <!-- 详细指标 -->
      <div class="health-metrics">
        <div v-for="(metric, index) in metrics" :key="index" class="metric-item">
          <div class="metric-label">{{ metric.name }}</div>
          <div class="metric-value">{{ metric.value }}</div>
          <el-progress
            :percentage="metric.percentage"
            :color="getProgressColor(metric.percentage)"
            :show-text="false"
            :stroke-width="4"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  title: string
  health: number
  status: 'healthy' | 'warning' | 'error'
  metrics: Array<{
    name: string
    value: number | string
    percentage: number
  }>
}

const props = defineProps<Props>()

const getStatusType = (health: number) => {
  if (health >= 80) return 'success'
  if (health >= 60) return 'warning'
  return 'danger'
}

const getStatusText = (status: string) => {
  switch (status) {
    case 'healthy': return '健康'
    case 'warning': return '警告'
    case 'error': return '错误'
    default: return '未知'
  }
}

const getProgressColor = (percentage: number) => {
  if (percentage >= 80) return '#00ff88'
  if (percentage >= 60) return '#ffd93d'
  return '#ff6b6b'
}
</script>

<style scoped>
.system-health-panel {
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid rgba(0, 212, 255, 0.1);
  border-radius: 12px;
  padding: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
  margin: 0;
}

.panel-content {
  display: flex;
  gap: 24px;
  align-items: center;
}

.health-chart {
  flex-shrink: 0;
}

.health-text {
  font-size: 24px;
  font-weight: 700;
  color: #e4e7ed;
}

.health-metrics {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.metric-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.metric-label {
  font-size: 12px;
  color: #909399;
  display: flex;
  justify-content: space-between;
}

.metric-value {
  font-size: 14px;
  font-weight: 600;
  color: #e4e7ed;
}

.metric-item :deep(.el-progress) {
  margin-top: 4px;
}
</style>