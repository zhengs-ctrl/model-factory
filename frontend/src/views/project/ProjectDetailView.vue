<template>
  <div class="project-detail-view">
    <PageHeader
      :title="project?.name || '项目详情'"
      subtitle="项目驾驶舱"
      :description="project?.description || '从项目进入任务、数据集、训练和模型流转。'"
    >
      <template #actions>
        <el-button :disabled="!project" @click="goToDatasets">数据中心</el-button>
        <el-button :disabled="!project" @click="goToModelsCenter()">模型中心</el-button>
        <el-button :disabled="!project || !hasRegisteredModels" @click="goToModelTesting">模型测试</el-button>
        <el-button :disabled="!project" @click="openProjectComparison">项目对比</el-button>
        <el-button type="primary" :disabled="!project" @click="goToTraining">进入训练管理</el-button>
      </template>
    </PageHeader>

    <WorkflowContextPanel
      eyebrow="Project Cockpit"
      :title="project?.name || '项目上下文'"
      :description="project?.description || '在当前项目中统一查看任务、关联数据集、项目排行和模型产出。'"
      :items="projectContextItems"
    >
      <el-button type="primary" :disabled="!project" @click="goToTraining">进入当前项目训练</el-button>
      <el-button :disabled="!project" @click="goToDatasets">按项目查看数据</el-button>
      <el-button :disabled="!project" @click="goToModelsCenter()">模型中心</el-button>
      <el-button :disabled="!project || !hasRegisteredModels" @click="goToModelTesting">模型测试</el-button>
    </WorkflowContextPanel>

    <el-row :gutter="16" class="mb-16">
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="数据集" :value="datasets.length" />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="训练任务" :value="tasks.length" />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="训练计划" :value="plans.length" />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="注册模型" :value="models.length" />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="项目最佳 mAP50" :value="bestMap50" />
      </el-col>
      <el-col :xs="24" :sm="12" :lg="4">
        <SummaryCard title="活跃任务" :value="activeTaskCount" />
      </el-col>
    </el-row>

    <SectionPanel title="项目主线">
      <div class="workflow-grid">
        <div class="workflow-card">
          <div class="workflow-card__eyebrow">数据准备</div>
          <strong>数据中心统一管理该项目的数据集、版本与 QC</strong>
          <p>当前项目关联 {{ datasets.length }} 个数据集，进入数据中心后可直接查看项目汇总、数据集详情和版本级统计。</p>
          <el-button @click="goToDatasets">打开数据中心</el-button>
        </div>
        <div class="workflow-card">
          <div class="workflow-card__eyebrow">训练迭代</div>
          <strong>任务是训练、自动刷榜和候选模型产出的承载体</strong>
          <p>本项目当前有 {{ tasks.length }} 个任务，任务内继续创建训练计划、运行自动刷榜、查看 Trial 和任务排行榜。</p>
          <el-button type="primary" @click="goToTraining">进入训练页</el-button>
        </div>
        <div class="workflow-card">
          <div class="workflow-card__eyebrow">模型流转</div>
          <strong>训练完成后先注册模型，再做模型测试、验收和审核</strong>
          <p>模型中心先承接训练产物注册；注册完成后，再进入模型测试页做批量评测、单图试用和评分。</p>
          <div class="workflow-card__actions">
            <el-button @click="goToModelsCenter()">打开模型中心</el-button>
            <el-button :disabled="!hasRegisteredModels" @click="goToModelTesting">模型测试</el-button>
          </div>
        </div>
      </div>
    </SectionPanel>

    <SectionPanel title="训练任务" class="mt-16">
      <el-table :data="tasks" empty-text="当前项目暂无训练任务，请前往训练管理页新建">
        <el-table-column prop="name" label="任务名称" min-width="190" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <StatusTag :status="row.status === 'active' ? 'running' : 'stopped'" :label="row.status" />
          </template>
        </el-table-column>
        <el-table-column prop="dataset_version_label" label="默认数据版本" min-width="180" show-overflow-tooltip />
        <el-table-column prop="base_model_label" label="默认基础模型" min-width="150" show-overflow-tooltip />
        <el-table-column label="更新时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column width="340" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="goToTaskTraining(row.id)">进入任务</el-button>
            <el-button text @click="goToTaskReport(row.id)">训练报告</el-button>
            <el-button text @click="goToTaskComparison(row.id)">实验对比</el-button>
            <el-button text @click="goToModelsCenter()">注册模型</el-button>
          </template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <el-row :gutter="16" class="mt-16">
      <el-col :xs="24" :xl="12">
        <SectionPanel title="关联数据集">
          <el-table :data="datasets" empty-text="暂无数据集">
            <el-table-column prop="name" label="名称" min-width="160" />
            <el-table-column prop="current_version" label="当前版本" width="120" />
            <el-table-column label="最近版本状态" width="140">
              <template #default="{ row }">{{ row.latest_version_status || row.status || '-' }}</template>
            </el-table-column>
            <el-table-column label="更新时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column width="180">
              <template #default>
                <el-button text @click="goToDatasets">查看详情</el-button>
                <el-button text type="primary" @click="goToTraining">去训练</el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-col>

      <el-col :xs="24" :xl="12">
        <SectionPanel title="项目排行榜">
          <el-table :data="leaderboard" empty-text="当前项目暂无可排行 Trial" @row-click="handleLeaderboardRowClick">
            <el-table-column prop="rank" label="#" width="60" />
            <el-table-column prop="task_name" label="任务" min-width="150" />
            <el-table-column prop="plan_name" label="最佳计划" min-width="170" show-overflow-tooltip />
            <el-table-column prop="exp_no" label="Trial" width="110" />
            <el-table-column prop="lineage_summary" label="来源" min-width="150" show-overflow-tooltip />
            <el-table-column prop="map50" label="mAP50" width="90" />
            <el-table-column prop="precision" label="Precision" width="90" />
            <el-table-column prop="recall" label="Recall" width="90" />
          </el-table>
        </SectionPanel>
      </el-col>
    </el-row>

    <SectionPanel title="已注册模型" class="mt-16">
      <el-table :data="models" empty-text="暂无模型">
        <el-table-column prop="name" label="名称" min-width="160" />
        <el-table-column prop="version" label="版本" width="110" />
        <el-table-column prop="status" label="状态" width="110" />
        <el-table-column prop="base_model" label="基础模型" min-width="140" show-overflow-tooltip />
        <el-table-column label="综合分" width="100">
          <template #default="{ row }">{{ row.latest_score_summary?.total_score ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="mAP50" width="100">
          <template #default="{ row }">{{ row.map50 ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="更新时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column width="240">
          <template #default="{ row }">
            <el-button text type="primary" @click="goToModelsCenter(row.id)">查看模型</el-button>
            <el-button text @click="goToModelTesting">模型测试</el-button>
          </template>
        </el-table-column>
      </el-table>
    </SectionPanel>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import SummaryCard from '@/components/common/SummaryCard.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'
import { buildProjectDatasetCenterLocation, buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, resolveProjectIdFromRoute } from '@/utils/projectRoutes'

const route = useRoute()
const router = useRouter()
const project = ref<any | null>(null)
const datasets = ref<any[]>([])
const tasks = ref<any[]>([])
const plans = ref<any[]>([])
const models = ref<any[]>([])
const leaderboard = ref<any[]>([])

const bestMap50 = computed(() => {
  const values = leaderboard.value.map((item) => Number(item.map50)).filter((item) => Number.isFinite(item))
  return values.length ? Math.max(...values).toFixed(3) : '-'
})

const activeTaskCount = computed(() => tasks.value.filter((item) => item.status === 'active').length)
const hasRegisteredModels = computed(() => models.value.length > 0)

const projectContextItems = computed(() => [
  { label: '项目类型', value: project.value?.task_type || '-' },
  { label: '训练任务', value: tasks.value.length || 0 },
  { label: '关联数据集', value: datasets.value.length || 0 },
  { label: '注册模型', value: models.value.length || 0 },
])
const projectId = computed(() => resolveProjectIdFromRoute(route))

const loadProjectDetail = async () => {
  if (!projectId.value) return
  const projectIdText = String(projectId.value)
  const [projectRes, datasetsRes, tasksRes, plansRes, modelsRes, leaderboardRes, baseModelsRes] = await Promise.all([
    api.project.getDetail(projectIdText),
    api.dataset.getList({ project_id: projectIdText, page_size: 100 }),
    api.training_tasks.getList({ project_id: projectIdText, page_size: 100 }),
    api.training_plans.getList({ project_id: projectIdText, page_size: 100 }),
    api.models.getRegistrations({ project_id: projectIdText, page_size: 100 }),
    api.project.getLeaderboard(projectIdText).catch(() => ({ data: [] })),
    api.baseModels.getList({ page_size: 100 }).catch(() => ({ data: { items: [] } })),
  ])

  project.value = projectRes.data
  const datasetItems = datasetsRes.data.items || []
  const versionResponses = await Promise.all(
    datasetItems.map((dataset: any) => api.dataset.getVersions(String(dataset.id)).catch(() => ({ data: [] }))),
  )
  const versionLabelById: Record<number, string> = {}
  datasetItems.forEach((dataset: any, index: number) => {
    const versions = versionResponses[index].data || []
    versions.forEach((version: any) => {
      versionLabelById[Number(version.id)] = `${dataset.name} / ${version.version}`
    })
  })

  const baseModelLabelById = (baseModelsRes.data.items || []).reduce((acc: Record<number, string>, item: any) => {
    acc[item.id] = item.display_name || item.name || `#${item.id}`
    return acc
  }, {})

  datasets.value = datasetItems.map((dataset: any, index: number) => ({
    ...dataset,
    latest_version_status: versionResponses[index].data?.[0]?.status || '',
  }))
  tasks.value = (tasksRes.data.items || []).map((task: any) => ({
    ...task,
    dataset_version_label: versionLabelById[Number(task.dataset_version_id)] || `版本 #${task.dataset_version_id}`,
    base_model_label: baseModelLabelById[Number(task.base_model_id)] || `模型 #${task.base_model_id}`,
  }))
  plans.value = plansRes.data.items || []
  models.value = modelsRes.data.items || []
  leaderboard.value = leaderboardRes.data || []
}

const goToTraining = () => {
  if (!project.value?.id) return
  router.push(buildProjectTrainingCenterLocation(project.value.id))
}

const goToModelTesting = () => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'evaluations'))
}

const goToTaskTraining = (taskId: number) => {
  if (!project.value?.id) return
  router.push(buildProjectTrainingCenterLocation(project.value.id, { task_id: taskId }))
}

const goToTaskComparison = (taskId: number) => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'evaluations', { task_id: taskId, tab: 'comparison' }))
}

const goToTaskReport = (taskId: number) => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'reports', { task_id: taskId }))
}

const goToDatasets = () => {
  if (!project.value?.id) return
  router.push(buildProjectDatasetCenterLocation(project.value.id))
}

const goToModelScoring = (taskId?: number) => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'evaluations', {
    tab: 'scoring',
    ...(taskId ? { task_id: taskId } : {}),
  }))
}

const goToModelsCenter = (modelId?: number) => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'models', {
    tab: modelId ? 'library' : 'registration',
    ...(modelId ? { model_id: modelId } : {}),
  }))
}

const openProjectComparison = () => {
  if (!project.value?.id) return
  router.push(buildProjectWorkspaceLocation(project.value.id, 'evaluations', {
    tab: 'comparison',
    mode: 'project_tasks',
  }))
}

const handleLeaderboardRowClick = (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  if (!row?.task_id) return
  goToTaskTraining(row.task_id)
}

watch(() => projectId.value, () => {
  loadProjectDetail().catch(() => undefined)
}, { immediate: true })

onMounted(() => {
  loadProjectDetail().catch(() => undefined)
})
</script>

<style scoped>
.mb-16 {
  margin-bottom: 16px;
}

.mt-16 {
  margin-top: 16px;
}

.workflow-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

.workflow-card {
  padding: 18px;
  border-radius: 14px;
  border: 1px solid rgba(148, 163, 184, 0.14);
  background: rgba(8, 15, 23, 0.3);
}

.workflow-card__eyebrow {
  margin-bottom: 10px;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #7dd3fc;
}

.workflow-card strong {
  display: block;
  margin-bottom: 8px;
  color: #f8fafc;
}

.workflow-card p {
  margin: 0 0 14px;
  color: #94a3b8;
  line-height: 1.7;
}

.workflow-card__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

@media (max-width: 1200px) {
  .workflow-grid {
    grid-template-columns: 1fr;
  }
}
</style>
