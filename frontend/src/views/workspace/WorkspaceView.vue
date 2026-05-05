<template>
  <div class="workspace-view">
    <PageHeader
      eyebrow="Workspace"
      title="工作台"
      subtitle="只保留核心训练运营概览"
      description="展示数据集、训练项目、训练任务和正在运行任务 4 类全局信息。每个区块只提供统计和简要列表，详细操作统一进入对应模块。"
    >
      <template #actions>
        <el-button type="primary" @click="router.push('/projects')">项目中心</el-button>
        <el-button @click="router.push('/training')">训练中心</el-button>
      </template>
    </PageHeader>

    <div class="workspace-grid">
      <SectionPanel title="数据集统计" :loading="loading">
        <template #headerExtra>
          <el-button text type="primary" @click="router.push('/datasets')">查看全部</el-button>
        </template>

        <div class="metric-row">
          <div class="metric-value">{{ overview.counts.datasets }}</div>
          <div class="metric-caption">全局数据集数量</div>
        </div>

        <div class="item-list">
          <button
            v-for="item in overview.recent_datasets"
            :key="`dataset-${item.id}`"
            class="list-item"
            type="button"
            @click="openDataset(item)"
          >
            <div class="list-item__main">
              <div class="list-item__title-row">
                <span class="list-item__title">{{ item.name }}</span>
                <span class="soft-badge">{{ item.current_version || '未设版本' }}</span>
              </div>
              <div class="list-item__meta">
                <span>{{ item.project_name || `项目 #${item.project_id}` }}</span>
                <span>{{ item.latest_version_status || '状态未知' }}</span>
              </div>
            </div>
            <span class="list-item__time">{{ formatDateTime(item.updated_at) || '-' }}</span>
          </button>
          <div v-if="!overview.recent_datasets.length" class="empty-state">暂无数据集</div>
        </div>
      </SectionPanel>

      <SectionPanel title="训练项目统计" :loading="loading">
        <template #headerExtra>
          <el-button text type="primary" @click="router.push('/projects')">查看全部</el-button>
        </template>

        <div class="metric-row">
          <div class="metric-value">{{ overview.counts.projects }}</div>
          <div class="metric-caption">项目空间数量</div>
        </div>

        <div class="item-list">
          <button
            v-for="item in overview.recent_projects"
            :key="`project-${item.id}`"
            class="list-item"
            type="button"
            @click="openProject(item.id)"
          >
            <div class="list-item__main">
              <div class="list-item__title-row">
                <span class="list-item__title">{{ item.name }}</span>
                <span :class="['soft-badge', item.status === 'active' ? 'soft-badge--success' : 'soft-badge--muted']">
                  {{ item.status || 'unknown' }}
                </span>
              </div>
              <div class="list-item__meta">
                <span>{{ item.task_type || '未设置任务类型' }}</span>
                <span>{{ item.description || '暂无项目描述' }}</span>
              </div>
            </div>
            <span class="list-item__time">{{ formatDateTime(item.updated_at) || '-' }}</span>
          </button>
          <div v-if="!overview.recent_projects.length" class="empty-state">暂无项目</div>
        </div>
      </SectionPanel>

      <SectionPanel title="训练任务统计" :loading="loading">
        <template #headerExtra>
          <el-button text type="primary" @click="router.push('/training')">查看全部</el-button>
        </template>

        <div class="metric-row">
          <div class="metric-value">{{ overview.counts.training_tasks }}</div>
          <div class="metric-caption">已创建训练任务数量</div>
        </div>

        <div class="item-list">
          <button
            v-for="item in overview.recent_training_tasks"
            :key="`task-${item.id}`"
            class="list-item"
            type="button"
            @click="openTrainingTask(item)"
          >
            <div class="list-item__main">
              <div class="list-item__title-row">
                <span class="list-item__title">{{ item.name }}</span>
                <span class="soft-badge">{{ item.base_model_label || '未设基础模型' }}</span>
              </div>
              <div class="list-item__meta">
                <span>{{ item.project_name || `项目 #${item.project_id}` }}</span>
                <span>{{ item.dataset_version_label ? `数据版本 ${item.dataset_version_label}` : '未绑定数据版本' }}</span>
                <span>{{ item.status || 'unknown' }}</span>
              </div>
            </div>
            <span class="list-item__time">{{ formatDateTime(item.updated_at) || '-' }}</span>
          </button>
          <div v-if="!overview.recent_training_tasks.length" class="empty-state">暂无训练任务</div>
        </div>
      </SectionPanel>

      <SectionPanel title="正在运行的任务统计" :loading="loading">
        <template #headerExtra>
          <el-button text type="primary" @click="router.push('/training')">查看全部</el-button>
        </template>

        <div class="metric-row">
          <div class="metric-value">{{ overview.counts.running_trials }}</div>
          <div class="metric-caption">当前活跃 Trial 数量</div>
        </div>

        <div class="item-list">
          <button
            v-for="item in overview.running_trials"
            :key="`trial-${item.id}`"
            class="list-item"
            type="button"
            @click="openRunningTrial(item)"
          >
            <div class="list-item__main">
              <div class="list-item__title-row">
                <span class="list-item__title">{{ item.exp_no }}</span>
                <StatusTag :status="item.status as any" />
              </div>
              <div class="list-item__meta">
                <span>{{ item.project_name || '未关联项目' }}</span>
                <span>{{ item.task_name || '未关联任务' }}</span>
                <span>{{ item.plan_name || `计划 #${item.plan_id}` }}</span>
              </div>
            </div>
            <span class="list-item__time">{{ formatDateTime(item.started_at || item.created_at) || '-' }}</span>
          </button>
          <div v-if="!overview.running_trials.length" class="empty-state">当前没有运行中的 Trial</div>
        </div>
      </SectionPanel>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { formatDateTime } from '@/utils/format'
import { buildProjectDatasetCenterLocation, buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation } from '@/utils/projectRoutes'

interface WorkspaceDatasetItem {
  id: number
  project_id: number
  project_name: string
  name: string
  current_version: string
  latest_version_status: string
  updated_at?: string | null
}

interface WorkspaceProjectItem {
  id: number
  name: string
  task_type: string
  status: string
  description: string
  updated_at?: string | null
}

interface WorkspaceTrainingTaskItem {
  id: number
  project_id: number
  project_name: string
  name: string
  status: string
  dataset_version_id?: number | null
  dataset_version_label: string
  base_model_id?: number | null
  base_model_label: string
  updated_at?: string | null
}

interface WorkspaceRunningTrialItem {
  id: number
  exp_no: string
  status: string
  plan_id: number
  plan_name: string
  project_id?: number | null
  project_name: string
  task_id?: number | null
  task_name: string
  started_at?: string | null
  created_at?: string | null
}

interface WorkspaceOverviewResponse {
  counts: {
    datasets: number
    projects: number
    training_tasks: number
    running_trials: number
  }
  recent_datasets: WorkspaceDatasetItem[]
  recent_projects: WorkspaceProjectItem[]
  recent_training_tasks: WorkspaceTrainingTaskItem[]
  running_trials: WorkspaceRunningTrialItem[]
}

const router = useRouter()
const loading = ref(false)
const overview = ref<WorkspaceOverviewResponse>({
  counts: {
    datasets: 0,
    projects: 0,
    training_tasks: 0,
    running_trials: 0,
  },
  recent_datasets: [],
  recent_projects: [],
  recent_training_tasks: [],
  running_trials: [],
})

const loadWorkspace = async () => {
  loading.value = true
  try {
    const response = await api.system.getWorkspaceOverview()
    overview.value = response.data
  } finally {
    loading.value = false
  }
}

const openProject = (projectId: number) => {
  router.push(buildProjectWorkspaceLocation(projectId, 'overview'))
}

const openDataset = (item: WorkspaceDatasetItem) => {
  router.push(buildProjectDatasetCenterLocation(item.project_id, { dataset_id: item.id }))
}

const openTrainingTask = (item: WorkspaceTrainingTaskItem) => {
  router.push(buildProjectTrainingCenterLocation(item.project_id, { task_id: item.id }))
}

const openRunningTrial = (item: WorkspaceRunningTrialItem) => {
  if (item.project_id) {
    router.push(buildProjectTrainingCenterLocation(item.project_id, {
      plan_id: item.plan_id,
      ...(item.task_id ? { task_id: item.task_id } : {}),
    }))
    return
  }

  router.push({
    path: `/training/${item.plan_id}`,
    query: item.task_id ? { task_id: String(item.task_id) } : undefined,
  })
}

onMounted(loadWorkspace)
</script>

<style scoped>
.workspace-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.metric-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 18px;
}

.metric-value {
  color: #10233f;
  font-size: 34px;
  font-weight: 700;
  line-height: 1;
}

.metric-caption {
  color: #7d8ba1;
  font-size: 13px;
}

.item-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.list-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  width: 100%;
  padding: 14px 16px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 14px;
  background: rgba(246, 249, 252, 0.9);
  cursor: pointer;
  text-align: left;
  transition:
    transform 160ms ease,
    border-color 160ms ease,
    box-shadow 160ms ease;
}

.list-item:hover {
  transform: translateY(-1px);
  border-color: rgba(21, 94, 239, 0.16);
  box-shadow: 0 14px 32px rgba(16, 35, 63, 0.08);
}

.list-item__main {
  min-width: 0;
  flex: 1;
}

.list-item__title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.list-item__title {
  color: #10233f;
  font-size: 14px;
  font-weight: 600;
  line-height: 1.4;
  word-break: break-all;
}

.list-item__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 10px;
  margin-top: 8px;
  color: #6b7b92;
  font-size: 12px;
  line-height: 1.5;
}

.list-item__time {
  flex-shrink: 0;
  color: #91a0b5;
  font-size: 12px;
  line-height: 1.4;
  text-align: right;
}

.soft-badge {
  display: inline-flex;
  align-items: center;
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
}

.soft-badge--success {
  background: rgba(22, 163, 74, 0.1);
  color: #15803d;
}

.soft-badge--muted {
  background: rgba(148, 163, 184, 0.12);
  color: #64748b;
}

.empty-state {
  padding: 28px 16px;
  border: 1px dashed rgba(148, 163, 184, 0.28);
  border-radius: 14px;
  color: #7d8ba1;
  font-size: 13px;
  text-align: center;
}

@media (max-width: 1200px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .metric-value {
    font-size: 30px;
  }

  .list-item {
    flex-direction: column;
  }

  .list-item__time {
    text-align: left;
  }
}
</style>
