<template>
  <SectionPanel title="活跃训练" icon="MagicStick">
    <template #headerExtra>
      <el-button type="primary" link size="small" @click="handleViewAll">
        查看全部
      </el-button>
    </template>

    <div v-if="activeRuns.length === 0" class="active-runs-panel__empty">
      <EmptyState
        title="暂无活跃训练"
        description="当前没有正在运行的训练任务"
        type="data"
      >
        <template #action>
          <el-button type="primary" @click="handleCreatePlan">
            创建训练计划
          </el-button>
        </template>
      </EmptyState>
    </div>

    <div v-else class="active-runs-panel__list">
      <div
        v-for="run in activeRuns"
        :key="run.id"
        class="active-runs-panel__item"
        @click="handleViewRun(run.id, $event)"
      >
        <div class="active-runs-panel__item-left">
          <div class="active-runs-panel__title">{{ run.title }}</div>
          <div class="active-runs-panel__subtitle">
            {{ run.projectName }} · {{ run.modelName }}
          </div>
        </div>

        <div class="active-runs-panel__item-right">
          <StatusTag :status="run.status" />
          <div class="active-runs-panel__progress">
            <el-progress
              :percentage="run.progress"
              :stroke-width="6"
              :show-text="false"
              :color="progressColor(run.status)"
            />
            <span class="active-runs-panel__progress-text">
              {{ run.progress }}%
            </span>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="active-runs-panel__footer">
        <span class="active-runs-panel__summary">
          共 {{ activeRuns.length }} 个活跃训练
        </span>
      </div>
    </template>
  </SectionPanel>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { MagicStick } from '@element-plus/icons-vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import type { StatusType } from '@/constants/status'
import { shouldIgnoreContainerClick } from '@/utils/interaction'

interface ActiveRun {
  id: string
  title: string
  projectName: string
  modelName: string
  status: StatusType
  progress: number
}

interface Props {
  activeRuns: ActiveRun[]
}

const props = defineProps<Props>()

const emit = defineEmits<{
  viewAll: []
  viewRun: [runId: string]
  createPlan: []
}>()

const progressColor = (status: StatusType): string => {
  if (status === 'completed') return '#67C23A'
  if (status === 'failed') return '#F56C6C'
  return '#00d4ff'
}

const handleViewAll = () => {
  emit('viewAll')
}

const handleViewRun = (runId: string, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  emit('viewRun', runId)
}

const handleCreatePlan = () => {
  emit('createPlan')
}
</script>

<style scoped>
.active-runs-panel__empty {
  padding: 40px 20px;
}

.active-runs-panel__list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.active-runs-panel__item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  background: #1b2530;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.active-runs-panel__item:hover {
  border-color: #00d4ff;
  background: rgba(0, 212, 255, 0.05);
  transform: translateX(4px);
}

.active-runs-panel__item-left {
  flex: 1;
  min-width: 0;
}

.active-runs-panel__title {
  font-size: 15px;
  font-weight: 600;
  color: #e4e7ed;
  margin-bottom: 4px;
}

.active-runs-panel__subtitle {
  font-size: 13px;
  color: #a8abb2;
}

.active-runs-panel__item-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 12px;
}

.active-runs-panel__progress {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 150px;
}

.active-runs-panel__progress-text {
  font-size: 12px;
  font-weight: 600;
  color: #e4e7ed;
  min-width: 45px;
  text-align: right;
}

.active-runs-panel__footer {
  font-size: 12px;
  color: #a8abb2;
}
</style>
