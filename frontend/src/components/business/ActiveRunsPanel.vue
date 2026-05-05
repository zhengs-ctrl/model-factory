<template>
  <div class="active-runs-panel">
    <div class="panel-header">
      <h3 class="panel-title">活跃任务</h3>
      <el-tag type="primary" size="small">{{ tasks.length }} 个运行中</el-tag>
    </div>
    
    <div class="panel-content">
      <div v-for="task in tasks" :key="task.id" class="task-item">
        <div class="task-icon">
          <el-icon size="24">
            <component :is="getTaskIcon(task.type)" />
          </el-icon>
        </div>
        
        <div class="task-info">
          <div class="task-name">{{ task.name }}</div>
          <div class="task-meta">
            <el-tag :type="getStatusType(task.status)" size="small">
              {{ getStatusText(task.status) }}
            </el-tag>
            <span class="task-time">{{ task.duration }}</span>
          </div>
        </div>
        
        <div class="task-progress">
          <el-progress
            :percentage="task.progress"
            :status="getProgressStatus(task.status)"
            :show-text="false"
            :stroke-width="4"
          />
          <span class="progress-text">{{ task.progress }}%</span>
        </div>
        
        <div class="task-actions">
          <el-button-group>
            <el-button type="text" size="small" @click="handleView(task)" title="查看">
              <el-icon><View /></el-icon>
            </el-button>
            <el-button type="text" size="small" @click="handleStop(task)" title="停止">
              <el-icon><Stop /></el-icon>
            </el-button>
          </el-button-group>
        </div>
      </div>
      
      <div v-if="tasks.length === 0" class="empty-state">
        <el-empty description="暂无活跃任务" :image-size="80" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { View, Stop, Cpu, VideoPlay } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'

interface Task {
  id: string
  name: string
  type: string
  status: string
  progress: number
  duration: string
}

interface Props {
  tasks: Task[]
}

const props = defineProps<Props>()

const getTaskIcon = (type: string) => {
  switch (type) {
    case 'training': return Cpu
    case 'export': return VideoPlay
    default: return Cpu
  }
}

const getStatusType = (status: string) => {
  switch (status) {
    case 'running': return 'primary'
    case 'completed': return 'success'
    case 'failed': return 'danger'
    case 'paused': return 'warning'
    default: return 'default'
  }
}

const getStatusText = (status: string) => {
  switch (status) {
    case 'running': return '运行中'
    case 'completed': return '已完成'
    case 'failed': return '失败'
    case 'paused': return '暂停'
    default: return '未知'
  }
}

const getProgressStatus = (status: string) => {
  switch (status) {
    case 'running': return undefined
    case 'completed': return 'success'
    case 'failed': return 'exception'
    default: return undefined
  }
}

const handleView = (task: Task) => {
  ElMessage.info(`查看任务: ${task.name}`)
}

const handleStop = (task: Task) => {
  ElMessage.warning(`停止任务: ${task.name}`)
}
</script>

<style scoped>
.active-runs-panel {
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
  max-height: 400px;
  overflow-y: auto;
}

.task-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: rgba(0, 212, 255, 0.05);
  border: 1px solid rgba(0, 212, 255, 0.1);
  border-radius: 8px;
  margin-bottom: 8px;
  transition: all 0.3s ease;
}

.task-item:hover {
  background: rgba(0, 212, 255, 0.1);
  border-color: rgba(0, 212, 255, 0.3);
}

.task-icon {
  width: 40px;
  height: 40px;
  background: rgba(0, 212, 255, 0.1);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #00d4ff;
  flex-shrink: 0;
}

.task-icon :deep(.el-icon) {
  font-size: 20px;
}

.task-info {
  flex: 1;
  min-width: 0;
}

.task-name {
  font-size: 14px;
  font-weight: 600;
  color: #e4e7ed;
  margin: 0 0 4px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.task-time {
  font-size: 12px;
  color: #909399;
}

.task-progress {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 80px;
}

.progress-text {
  font-size: 12px;
  color: #909399;
}

.task-actions {
  flex-shrink: 0;
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200px;
}

/* 滚动条样式 */
.panel-content::-webkit-scrollbar {
  width: 6px;
}

.panel-content::-webkit-scrollbar-track {
  background: rgba(0, 212, 255, 0.05);
  border-radius: 3px;
}

.panel-content::-webkit-scrollbar-thumb {
  background: rgba(0, 212, 255, 0.3);
  border-radius: 3px;
}

.panel-content::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 212, 255, 0.5);
}
</style>