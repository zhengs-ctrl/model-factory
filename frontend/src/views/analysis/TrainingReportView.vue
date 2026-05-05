<template>
  <div class="training-report-view">
    <PageHeader title="训练报告" subtitle="按训练任务查看报告结论，并从当前任务的已完成 Trial 生成新报告">
      <template #actions>
        <el-button type="primary" :disabled="!currentTaskId || selectedTrials.length === 0" @click="createReport">
          生成任务报告
        </el-button>
      </template>
    </PageHeader>

    <WorkflowContextPanel
      eyebrow="Reports"
      title="报告页只服务当前任务"
      description="这里不再作为孤立报表入口，而是围绕当前项目和任务查看已有报告、生成新报告，并继续回到实验对比或训练管理。"
      :items="reportContextItems"
    >
      <el-button :disabled="!currentProjectId || !currentTaskId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!currentProjectId || !currentTaskId" @click="openComparison">实验对比</el-button>
      <el-button :disabled="!currentProjectId" @click="openModelScoring">模型评分</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="报告范围" :loading="projectsLoading || tasksLoading">
      <div class="toolbar-grid">
        <el-form-item label="项目" class="toolbar-item">
          <el-select v-model="currentProjectId" placeholder="选择项目" filterable style="width: 100%" :disabled="projectSelectionLocked" @change="handleProjectChange">
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="训练任务" class="toolbar-item">
          <el-select
            v-model="currentTaskId"
            placeholder="选择训练任务"
            filterable
            style="width: 100%"
            :disabled="trainingTasks.length === 0"
            @change="handleTaskChange"
          >
            <el-option v-for="task in trainingTasks" :key="task.id" :label="task.name" :value="task.id" />
          </el-select>
        </el-form-item>
      </div>
      <div class="toolbar-hint">
        <el-tag effect="plain">按训练任务生成报告</el-tag>
        <el-tag effect="plain" type="info">默认全选当前任务下所有已完成 Trial</el-tag>
        <el-tag v-if="hasActiveReports" effect="plain" type="warning">存在生成中的报告，列表会自动刷新</el-tag>
      </div>
    </SectionPanel>

    <SectionPanel title="已有报告" class="mt-16" :loading="reportsLoading">
      <el-table :data="reports" empty-text="当前任务暂无报告" @row-click="selectReport">
        <el-table-column prop="name" label="报告名称" min-width="220" />
        <el-table-column prop="task_name_snapshot" label="训练任务" min-width="180" show-overflow-tooltip />
        <el-table-column label="覆盖 Trial" width="100">
          <template #default="{ row }">{{ row.summary_json?.trial_count ?? (row.trial_ids?.length || 0) }}</template>
        </el-table-column>
        <el-table-column label="最佳 Trial" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.summary_json?.best_trial_label || '-' }}</template>
        </el-table-column>
        <el-table-column label="最佳 mAP50" width="110">
          <template #default="{ row }">{{ formatMetric(row.summary_json?.best_map50) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">{{ reportStatusLabel(row.status) }}</template>
        </el-table-column>
        <el-table-column label="生成时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click.stop="selectReport(row)">查看摘要</el-button>
            <el-button
              type="primary"
              link
              :disabled="row.status !== 'completed'"
              @click.stop="openFullReport(row)"
            >
              查看完整报告
            </el-button>
            <el-tooltip v-if="row.error_message" :content="row.error_message" placement="top">
              <el-tag type="danger" effect="plain">错误详情</el-tag>
            </el-tooltip>
          </template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <SectionPanel title="报告摘要" class="mt-16">
      <el-empty v-if="!selectedReport" description="请先在上方选择一份报告查看摘要" />
      <template v-else>
        <div class="summary-grid">
          <div class="summary-card">
            <span class="summary-card__label">项目</span>
            <strong class="summary-card__value">{{ selectedReport.summary_json?.project_name || selectedProjectName || '-' }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">训练任务</span>
            <strong class="summary-card__value">{{ selectedReport.task_name_snapshot || selectedTaskName || '-' }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">覆盖 Trial</span>
            <strong class="summary-card__value">{{ selectedReport.summary_json?.trial_count ?? (selectedReport.trial_ids?.length || 0) }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">已完成 Trial</span>
            <strong class="summary-card__value">{{ selectedReport.summary_json?.completed_trial_count ?? 0 }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">最佳 Trial</span>
            <strong class="summary-card__value">{{ selectedReport.summary_json?.best_trial_label || '-' }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">最佳 mAP50</span>
            <strong class="summary-card__value">{{ formatMetric(selectedReport.summary_json?.best_map50) }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">平均 mAP50</span>
            <strong class="summary-card__value">{{ formatMetric(selectedReport.summary_json?.avg_map50) }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">平均 mAP50-95</span>
            <strong class="summary-card__value">{{ formatMetric(selectedReport.summary_json?.avg_map50_95) }}</strong>
          </div>
        </div>

        <div class="report-conclusion">
          <div class="report-conclusion__eyebrow">结论摘要</div>
          <p>{{ selectedReport.summary_json?.recommendation || '当前报告暂无结论摘要。' }}</p>
          <el-button
            type="primary"
            plain
            :disabled="selectedReport.status !== 'completed'"
            @click="openFullReport(selectedReport)"
          >
            查看完整 HTML 报告
          </el-button>
        </div>

        <el-table
          :data="selectedReport.summary_json?.ranking_rows || []"
          class="mt-16"
          empty-text="当前报告没有可展示的排行数据"
        >
          <el-table-column prop="trial_label" label="Trial" min-width="130" />
          <el-table-column prop="plan_name" label="训练计划" min-width="180" show-overflow-tooltip />
          <el-table-column prop="base_model_name" label="基础模型" min-width="150" show-overflow-tooltip />
          <el-table-column prop="dataset_version_label" label="数据版本" min-width="180" show-overflow-tooltip />
          <el-table-column prop="training_mode" label="训练类型" width="110" />
          <el-table-column label="mAP50" width="100">
            <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
          </el-table-column>
          <el-table-column label="mAP50-95" width="110">
            <template #default="{ row }">{{ formatMetric(row.map50_95) }}</template>
          </el-table-column>
          <el-table-column label="Precision" width="100">
            <template #default="{ row }">{{ formatMetric(row.precision) }}</template>
          </el-table-column>
          <el-table-column label="Recall" width="100">
            <template #default="{ row }">{{ formatMetric(row.recall) }}</template>
          </el-table-column>
          <el-table-column label="耗时(s)" width="100">
            <template #default="{ row }">{{ row.duration_sec ?? '-' }}</template>
          </el-table-column>
        </el-table>
      </template>
    </SectionPanel>

    <SectionPanel title="候选 Trial" class="mt-16" :loading="trialsLoading">
      <div class="candidate-toolbar">
        <div class="candidate-toolbar__meta">
          <span>当前任务已完成 Trial：{{ candidateTrials.length }}</span>
          <span>已选择：{{ selectedTrials.length }}</span>
        </div>
        <div class="candidate-toolbar__actions">
          <el-button :disabled="candidateTrials.length === 0" @click="selectAllTrials">恢复默认全选</el-button>
          <el-button type="primary" :disabled="!currentTaskId || selectedTrials.length === 0" @click="createReport">
            生成任务报告
          </el-button>
        </div>
      </div>

      <el-table
        ref="trialTableRef"
        :data="candidateTrials"
        row-key="trial_id"
        empty-text="当前任务没有已完成 Trial"
        @selection-change="handleTrialSelectionChange"
      >
        <el-table-column type="selection" width="55" reserve-selection />
        <el-table-column label="Trial" min-width="120">
          <template #default="{ row }">{{ trialLabel(row) }}</template>
        </el-table-column>
        <el-table-column prop="plan_name" label="训练计划" min-width="180" show-overflow-tooltip />
        <el-table-column prop="base_model_name" label="基础模型" min-width="150" show-overflow-tooltip />
        <el-table-column prop="dataset_version_label" label="数据版本" min-width="180" show-overflow-tooltip />
        <el-table-column prop="training_mode" label="训练类型" width="110" />
        <el-table-column label="关键参数" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">{{ configSummary(row.config) }}</template>
        </el-table-column>
        <el-table-column label="mAP50" width="100">
          <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
        </el-table-column>
        <el-table-column label="mAP50-95" width="110">
          <template #default="{ row }">{{ formatMetric(row.map50_95) }}</template>
        </el-table-column>
        <el-table-column label="完成时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.finished_at) }}</template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <el-dialog v-model="previewVisible" :title="previewTitle" width="92%" top="4vh" append-to-body>
      <div v-loading="previewLoading" class="report-preview-wrap">
        <iframe v-if="previewHtml" class="report-preview-frame" :srcdoc="previewHtml" />
        <el-empty v-else description="暂无可预览内容" />
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { TableInstance } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'
import { buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute, resolveTaskIdFromRoute } from '@/utils/projectRoutes'

const route = useRoute()
const router = useRouter()

const projectsLoading = ref(false)
const tasksLoading = ref(false)
const reportsLoading = ref(false)
const trialsLoading = ref(false)

const projects = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const reports = ref<any[]>([])
const candidateTrials = ref<any[]>([])
const selectedTrials = ref<any[]>([])
const selectedReport = ref<any | null>(null)

const currentProjectId = ref<number | undefined>()
const currentTaskId = ref<number | undefined>()
const projectSelectionLocked = computed(() => isProjectWorkspaceRoute(route) && Boolean(resolveProjectIdFromRoute(route)))

const previewVisible = ref(false)
const previewLoading = ref(false)
const previewTitle = ref('')
const previewHtml = ref('')
const trialTableRef = ref<TableInstance>()
let pollTimer: number | null = null

const selectedProjectName = computed(() =>
  projects.value.find((item) => item.id === currentProjectId.value)?.name || '',
)

const selectedTaskName = computed(() =>
  trainingTasks.value.find((item) => item.id === currentTaskId.value)?.name || '',
)

const hasActiveReports = computed(() =>
  reports.value.some((item) => ['pending', 'running'].includes(item.status)),
)
const reportContextItems = computed(() => [
  { label: '当前项目', value: selectedProjectName.value || '未选择' },
  { label: '当前任务', value: selectedTaskName.value || '未选择' },
  { label: '已有报告', value: reports.value.length || 0 },
  { label: '候选 Trial', value: candidateTrials.value.length || 0 },
])

const parseRouteNumber = (value: unknown): number | undefined => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

const formatMetric = (value: any) => {
  if (value === null || value === undefined || value === '') return '-'
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric.toFixed(4).replace(/0+$/, '').replace(/\.$/, '') : String(value)
}

const reportStatusLabel = (status?: string) => {
  return (
    {
      pending: '排队中',
      running: '生成中',
      completed: '已完成',
      failed: '失败',
    }[status || ''] || (status || '-')
  )
}

const trialLabel = (row: any) => {
  const expNo = String(row?.exp_no || '').trim()
  return expNo || `Trial #${row?.trial_id ?? '-'}`
}

const configSummary = (config?: Record<string, any>) => {
  const payload = config || {}
  const parts = ['epochs', 'imgsz', 'batch', 'optimizer', 'lr0']
    .filter((key) => payload[key] !== undefined && payload[key] !== null && payload[key] !== '')
    .map((key) => `${key}=${payload[key]}`)
  return parts.join(', ') || '-'
}

const buildDefaultReportName = () => {
  const now = new Date()
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${selectedTaskName.value || '训练任务'} 报告 ${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}`
}

const syncRoute = () => {
  const query = {
    ...(currentProjectId.value ? { project_id: String(currentProjectId.value) } : {}),
    ...(currentTaskId.value ? { task_id: String(currentTaskId.value) } : {}),
  }
  if (isProjectWorkspaceRoute(route) && currentProjectId.value) {
    router.replace(buildProjectWorkspaceLocation(currentProjectId.value, 'reports', query))
    return
  }
  router.replace({
    path: '/analysis/training-report',
    query,
  })
}

const loadProjects = async () => {
  projectsLoading.value = true
  try {
    const response = await api.project.getList({ page_size: 100 })
    projects.value = response.data.items || []
    const routeProjectId = resolveProjectIdFromRoute(route)
    currentProjectId.value = projects.value.find((item) => item.id === routeProjectId)?.id || projects.value[0]?.id
  } finally {
    projectsLoading.value = false
  }
}

const loadTrainingTasks = async (projectId?: number) => {
  trainingTasks.value = []
  currentTaskId.value = undefined
  if (!projectId) return
  tasksLoading.value = true
  try {
    const response = await api.training_tasks.getList({ project_id: projectId, page_size: 200 })
    trainingTasks.value = response.data.items || []
    const routeTaskId = resolveTaskIdFromRoute(route)
    currentTaskId.value = trainingTasks.value.find((item) => item.id === routeTaskId)?.id || trainingTasks.value[0]?.id
  } finally {
    tasksLoading.value = false
  }
}

const applyDefaultTrialSelection = async () => {
  await nextTick()
  const table = trialTableRef.value
  if (!table) return
  table.clearSelection()
  candidateTrials.value.forEach((row) => {
    table.toggleRowSelection(row, true)
  })
}

const loadReports = async () => {
  if (!currentProjectId.value || !currentTaskId.value) {
    reports.value = []
    selectedReport.value = null
    return
  }
  reportsLoading.value = true
  try {
    const response = await api.reports.getList({
      project_id: currentProjectId.value,
      task_id: currentTaskId.value,
      page_size: 100,
    })
    reports.value = response.data.items || []
    const currentSelectedId = selectedReport.value?.id
    selectedReport.value = reports.value.find((item) => item.id === currentSelectedId) || reports.value[0] || null
  } finally {
    reportsLoading.value = false
  }
}

const loadCandidateTrials = async () => {
  candidateTrials.value = []
  selectedTrials.value = []
  if (!currentTaskId.value) return
  trialsLoading.value = true
  try {
    const response = await api.experimentComparison.getTaskTrials({ task_id: currentTaskId.value, status: 'completed' })
    candidateTrials.value = response.data || []
    await applyDefaultTrialSelection()
  } finally {
    trialsLoading.value = false
  }
}

const loadScopedData = async () => {
  syncRoute()
  await Promise.all([loadReports(), loadCandidateTrials()])
}

const handleProjectChange = async () => {
  await loadTrainingTasks(currentProjectId.value)
  await loadScopedData()
}

const handleTaskChange = async () => {
  await loadScopedData()
}

const openTraining = () => {
  if (!currentProjectId.value || !currentTaskId.value) return
  router.push(buildProjectTrainingCenterLocation(currentProjectId.value, {
    task_id: currentTaskId.value,
  }))
}

const openComparison = () => {
  if (!currentProjectId.value || !currentTaskId.value) return
  router.push(buildProjectWorkspaceLocation(currentProjectId.value, 'evaluations', {
    task_id: currentTaskId.value,
    tab: 'comparison',
  }))
}

const openModelScoring = () => {
  if (!currentProjectId.value) return
  router.push(buildProjectWorkspaceLocation(currentProjectId.value, 'evaluations', {
    tab: 'scoring',
    ...(currentTaskId.value ? { task_id: currentTaskId.value } : {}),
  }))
}

const handleTrialSelectionChange = (rows: any[]) => {
  selectedTrials.value = rows
}

const selectAllTrials = async () => {
  await applyDefaultTrialSelection()
}

const selectReport = (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  selectedReport.value = row
}

const openFullReport = async (row: any) => {
  previewVisible.value = true
  previewTitle.value = `${row.name} · ${row.task_name_snapshot || selectedTaskName.value || ''}`
  previewLoading.value = true
  previewHtml.value = ''
  try {
    const response = await api.reports.getHtml(row.id)
    previewHtml.value = typeof response.data === 'string' ? response.data : ''
  } catch (error: any) {
    previewVisible.value = false
    ElMessage.error(error?.response?.data?.detail || '报告预览加载失败')
  } finally {
    previewLoading.value = false
  }
}

const createReport = async () => {
  if (!currentProjectId.value || !currentTaskId.value) {
    ElMessage.warning('请先选择项目和训练任务')
    return
  }
  if (selectedTrials.value.length === 0) {
    ElMessage.warning('请至少选择一个已完成 Trial')
    return
  }
  try {
    await api.reports.create({
      project_id: currentProjectId.value,
      task_id: currentTaskId.value,
      name: buildDefaultReportName(),
      trial_ids: selectedTrials.value.map((trial) => Number(trial.trial_id)),
    })
    ElMessage.success('报告任务已创建')
    await loadReports()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '报告创建失败')
  }
}

const startPolling = () => {
  if (pollTimer !== null) return
  pollTimer = window.setInterval(() => {
    void loadReports()
  }, 5000)
}

const stopPolling = () => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

watch(hasActiveReports, (active) => {
  if (active) startPolling()
  else stopPolling()
}, { immediate: true })

watch(
  () => route.fullPath,
  async () => {
    const isReportRoute = route.path === '/analysis/training-report' || route.meta.workspaceSection === 'reports'
    if (!isReportRoute) return
    await loadProjects()
    await loadTrainingTasks(currentProjectId.value)
    await loadScopedData()
  },
)

onMounted(async () => {
  await loadProjects()
  await loadTrainingTasks(currentProjectId.value)
  await loadScopedData()
})

onBeforeUnmount(() => {
  stopPolling()
})
</script>

<style scoped>
.mt-16 {
  margin-top: 16px;
}

.toolbar-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 360px));
  gap: 16px;
}

.toolbar-item {
  margin-bottom: 0;
}

.toolbar-hint {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
}

.summary-card {
  padding: 14px 16px;
  border-radius: 12px;
  background: #111827;
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.summary-card__label {
  display: block;
  font-size: 12px;
  color: #94a3b8;
  margin-bottom: 6px;
}

.summary-card__value {
  color: #f8fafc;
}

.report-conclusion {
  margin-top: 16px;
  padding: 18px 20px;
  border-radius: 16px;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
  color: #e2e8f0;
}

.report-conclusion__eyebrow {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #93c5fd;
  margin-bottom: 8px;
}

.report-conclusion p {
  margin: 0 0 14px;
  line-height: 1.6;
}

.candidate-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.candidate-toolbar__meta {
  display: flex;
  gap: 12px;
  color: #94a3b8;
  font-size: 13px;
  flex-wrap: wrap;
}

.candidate-toolbar__actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.report-preview-wrap {
  min-height: 70vh;
}

.report-preview-frame {
  width: 100%;
  min-height: 72vh;
  border: none;
  background: #fff;
  border-radius: 12px;
}
</style>
