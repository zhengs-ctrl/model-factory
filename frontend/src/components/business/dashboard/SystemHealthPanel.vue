<template>
  <SectionPanel title="系统健康" icon="Monitor">
    <template #headerExtra>
      <el-tag :type="healthType" size="small">
        {{ healthStatus }}
      </el-tag>
    </template>

    <div class="system-health-panel">
      <div class="system-health-panel__item">
        <div class="system-health-panel__label">
          <el-icon :size="16" color="#a8abb2">
            <Cpu />
          </el-icon>
          <span>CPU 使用率</span>
        </div>
        <div class="system-health-panel__value">
          <span :class="['value', `value-${getLevel(cpuUsage)}`]">
            {{ cpuUsage }}%
          </span>
        </div>
      </div>

      <div class="system-health-panel__item">
        <div class="system-health-panel__label">
          <el-icon :size="16" color="#a8abb2">
            <Operation />
          </el-icon>
          <span>GPU 使用率</span>
        </div>
        <div class="system-health-panel__value">
          <span :class="['value', `value-${getLevel(gpuUsage)}`]">
            {{ gpuUsage }}%
          </span>
        </div>
      </div>

      <div class="system-health-panel__item">
        <div class="system-health-panel__label">
          <el-icon :size="16" color="#a8abb2">
            <Coin />
          </el-icon>
          <span>内存使用率</span>
        </div>
        <div class="system-health-panel__value">
          <span :class="['value', `value-${getLevel(memoryUsage)}`]">
            {{ memoryUsage }}%
          </span>
        </div>
      </div>

      <div class="system-health-panel__item">
        <div class="system-health-panel__label">
          <el-icon :size="16" color="#a8abb2">
            <Files />
          </el-icon>
          <span>磁盘使用率</span>
        </div>
        <div class="system-health-panel__value">
          <span :class="['value', `value-${getLevel(diskUsage)}`]">
            {{ diskUsage }}%
          </span>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="system-health-panel__footer">
        <span class="system-health-panel__uptime">
          系统运行时间: {{ uptime }}
        </span>
        <el-button type="primary" link size="small">
          查看详情
        </el-button>
      </div>
    </template>
  </SectionPanel>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Monitor, Cpu, Operation, Coin, Files } from '@element-plus/icons-vue'
import SectionPanel from '@/components/common/SectionPanel.vue'

interface Props {
  cpuUsage: number
  gpuUsage: number
  memoryUsage: number
  diskUsage: number
  uptime: string
}

const props = defineProps<Props>()

const healthStatus = computed(() => {
  const avgUsage = (props.cpuUsage + props.gpuUsage + props.memoryUsage + props.diskUsage) / 4
  if (avgUsage > 80) return '危险'
  if (avgUsage > 60) return '警告'
  return '正常'
})

const healthType = computed(() => {
  const avgUsage = (props.cpuUsage + props.gpuUsage + props.memoryUsage + props.diskUsage) / 4
  if (avgUsage > 80) return 'danger'
  if (avgUsage > 60) return 'warning'
  return 'success'
})

const getLevel = (value: number): 'high' | 'medium' | 'low' => {
  if (value > 80) return 'high'
  if (value > 60) return 'medium'
  return 'low'
}
</script>

<style scoped>
.system-health-panel {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.system-health-panel__item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.system-health-panel__label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #a8abb2;
}

.system-health-panel__value {
  font-size: 24px;
  font-weight: 600;
}

.system-health-panel__value .value {
  color: #e4e7ed;
}

.system-health-panel__value .value-low {
  color: #67C23A;
}

.system-health-panel__value .value-medium {
  color: #E6A23C;
}

.system-health-panel__value .value-high {
  color: #F56C6C;
  animation: pulse 2s ease-in-out infinite;
}

.system-health-panel__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.system-health-panel__uptime {
  font-size: 12px;
  color: #a8abb2;
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.6;
  }
}
</style>
