<template>
  <div class="model-scoring-view">
    <PageHeader title="模型评分" subtitle="在项目内查看模型综合评分，并对注册模型发起或重跑评分" />

    <WorkflowContextPanel
      eyebrow="Scoring"
      title="模型评分以项目为主，并保留任务上下文"
      description="评分当前仍以项目内已注册模型为统计范围。如果你是从任务链路进入，这里会保留项目/任务来源，方便继续回到训练、报告或审批。"
      :items="scoringContextItems"
    >
      <el-button :disabled="!projectId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!projectId || !currentTaskId" @click="openTrainingReport">训练报告</el-button>
      <el-button :disabled="!projectId" @click="openApproval">模型审批</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="评分范围" :loading="projectsLoading">
      <div class="toolbar-grid">
        <el-form-item label="项目" class="toolbar-item">
          <el-select v-model="projectId" placeholder="选择项目" filterable style="width: 100%" @change="handleProjectChange">
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </el-form-item>
      </div>
      <div class="toolbar-hint">
        <el-tag effect="plain">项目内模型评分榜</el-tag>
        <el-tag v-if="hasActiveScores" effect="plain" type="warning">存在运行中的评分任务，列表会自动刷新</el-tag>
      </div>
    </SectionPanel>

    <SectionPanel title="评分结果" class="mt-16" :loading="loading">
      <el-table :data="scoredModels" empty-text="当前项目暂无已注册模型">
        <el-table-column type="index" width="60" label="#" />
        <el-table-column prop="name" label="模型" min-width="180" />
        <el-table-column prop="version" label="版本" width="110" />
        <el-table-column prop="trial_id" label="Trial" width="100" />
        <el-table-column prop="status" label="模型状态" width="110" />
        <el-table-column label="评分状态" width="120">
          <template #default="{ row }">{{ scoreStatusLabel(row.latest_score_summary?.status) }}</template>
        </el-table-column>
        <el-table-column label="精度分" width="100">
          <template #default="{ row }">{{ formatScore(row.latest_score_summary?.accuracy_score) }}</template>
        </el-table-column>
        <el-table-column label="工程分" width="100">
          <template #default="{ row }">{{ formatScore(row.latest_score_summary?.engineering_score) }}</template>
        </el-table-column>
        <el-table-column label="综合分" width="100">
          <template #default="{ row }">{{ formatScore(row.latest_score_summary?.total_score) }}</template>
        </el-table-column>
        <el-table-column label="mAP50" width="100">
          <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
        </el-table-column>
        <el-table-column label="Precision" width="100">
          <template #default="{ row }">{{ formatMetric(row.precision) }}</template>
        </el-table-column>
        <el-table-column label="Recall" width="100">
          <template #default="{ row }">{{ formatMetric(row.recall) }}</template>
        </el-table-column>
        <el-table-column label="最近评分时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.latest_score_summary?.updated_at || row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button
              text
              type="primary"
              :disabled="!row.latest_score_summary"
              @click="openScoreDetail(row)"
            >
              查看评分
            </el-button>
            <el-button
              text
              type="success"
              :loading="scoreSubmittingId === row.id"
              @click="runScore(row)"
            >
              {{ row.latest_score_summary ? '重新评分' : '发起评分' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <el-dialog v-model="detailVisible" title="模型评分详情" width="860px" append-to-body>
      <div v-loading="detailLoading" class="detail-wrap">
        <template v-if="detailData">
          <div class="summary-grid">
            <div class="summary-card">
              <span class="summary-card__label">模型</span>
              <strong class="summary-card__value">{{ detailData.model_name }} / {{ detailData.model_version }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">评分状态</span>
              <strong class="summary-card__value">{{ scoreStatusLabel(detailData.status) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">精度分</span>
              <strong class="summary-card__value">{{ formatScore(detailData.accuracy_score) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">工程分</span>
              <strong class="summary-card__value">{{ formatScore(detailData.engineering_score) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">综合分</span>
              <strong class="summary-card__value">{{ formatScore(detailData.total_score) }}</strong>
            </div>
          </div>

          <el-alert
            v-if="detailData.error_message"
            class="mt-16"
            :title="detailData.error_message"
            type="warning"
            :closable="false"
            show-icon
          />

          <SectionPanel title="评分权重" class="mt-16">
            <div class="tag-grid">
              <el-tag effect="plain">精度组 = {{ detailData.weights?.groups?.accuracy ?? 70 }}</el-tag>
              <el-tag effect="plain">工程组 = {{ detailData.weights?.groups?.engineering ?? 30 }}</el-tag>
              <el-tag effect="plain">mAP50 = {{ detailData.weights?.accuracy?.map50 ?? 25 }}</el-tag>
              <el-tag effect="plain">mAP50-95 = {{ detailData.weights?.accuracy?.map50_95 ?? 25 }}</el-tag>
              <el-tag effect="plain">Precision = {{ detailData.weights?.accuracy?.precision ?? 10 }}</el-tag>
              <el-tag effect="plain">Recall = {{ detailData.weights?.accuracy?.recall ?? 10 }}</el-tag>
            </div>
          </SectionPanel>

          <SectionPanel title="精度快照" class="mt-16">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="mAP50">{{ formatMetric(detailData.metrics_snapshot?.map50) }}</el-descriptions-item>
              <el-descriptions-item label="mAP50-95">{{ formatMetric(detailData.metrics_snapshot?.map50_95) }}</el-descriptions-item>
              <el-descriptions-item label="Precision">{{ formatMetric(detailData.metrics_snapshot?.precision) }}</el-descriptions-item>
              <el-descriptions-item label="Recall">{{ formatMetric(detailData.metrics_snapshot?.recall) }}</el-descriptions-item>
              <el-descriptions-item label="缺失字段" :span="2">
                {{ (detailData.metrics_snapshot?.missing_fields || []).join(', ') || '-' }}
              </el-descriptions-item>
            </el-descriptions>
          </SectionPanel>

          <SectionPanel title="工程性快照" class="mt-16">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="基准模式">{{ detailData.benchmark_snapshot?.measurement_mode || '-' }}</el-descriptions-item>
              <el-descriptions-item label="GPU">{{ detailData.benchmark_snapshot?.gpu_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="输入尺寸">{{ detailData.benchmark_snapshot?.input_size || '-' }}</el-descriptions-item>
              <el-descriptions-item label="Batch">{{ detailData.benchmark_snapshot?.batch_size || '-' }}</el-descriptions-item>
              <el-descriptions-item label="模型大小(MB)">{{ formatMetric(detailData.benchmark_snapshot?.model_size_mb) }}</el-descriptions-item>
              <el-descriptions-item label="推理时延(ms)">{{ formatMetric(detailData.benchmark_snapshot?.latency_ms) }}</el-descriptions-item>
              <el-descriptions-item label="吞吐(FPS)">{{ formatMetric(detailData.benchmark_snapshot?.throughput_fps) }}</el-descriptions-item>
              <el-descriptions-item label="峰值显存(MB)">{{ formatMetric(detailData.benchmark_snapshot?.peak_memory_mb) }}</el-descriptions-item>
            </el-descriptions>
          </SectionPanel>
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const projectsLoading = ref(false)
const loading = ref(false)
const projects = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const models = ref<any[]>([])
const projectId = ref<number | undefined>()
const currentTaskId = ref<number | undefined>()
const scoreSubmittingId = ref<number | null>(null)
const detailVisible = ref(false)
const detailLoading = ref(false)
const detailData = ref<any | null>(null)
let pollTimer: number | null = null

const scoredModels = computed(() =>
  [...models.value]
    .sort((a, b) => {
      const scoreA = Number(a.latest_score_summary?.total_score ?? -1)
      const scoreB = Number(b.latest_score_summary?.total_score ?? -1)
      if (scoreA !== scoreB) return scoreB - scoreA
      return Number(b.id || 0) - Number(a.id || 0)
    }),
)

const hasActiveScores = computed(() =>
  models.value.some((item) => ['pending', 'running'].includes(item.latest_score_summary?.status)),
)
const currentProjectName = computed(() =>
  projects.value.find((item) => item.id === projectId.value)?.name || '',
)
const currentTaskName = computed(() =>
  trainingTasks.value.find((item) => item.id === currentTaskId.value)?.name || '',
)
const scoringContextItems = computed(() => [
  { label: '当前项目', value: currentProjectName.value || '未选择' },
  { label: '任务来源', value: currentTaskName.value || '项目级评分' },
  { label: '已注册模型', value: models.value.length || 0 },
  { label: '运行中评分', value: models.value.filter((item) => ['pending', 'running'].includes(item.latest_score_summary?.status)).length || 0 },
])

const formatMetric = (value: any) => {
  if (value === null || value === undefined || value === '') return '-'
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric.toFixed(4).replace(/0+$/, '').replace(/\.$/, '') : String(value)
}

const formatScore = (value: any) => {
  if (value === null || value === undefined || value === '') return '-'
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric.toFixed(2) : String(value)
}

const scoreStatusLabel = (status?: string) => {
  return (
    {
      pending: '排队中',
      running: '评分中',
      completed: '已完成',
      failed: '失败',
    }[status || ''] || '未评分'
  )
}

const loadProjects = async () => {
  projectsLoading.value = true
  try {
    const response = await api.project.getList({ page_size: 100 })
    projects.value = response.data.items || []
    const queryProjectId = Number(route.query.project_id)
    projectId.value = projects.value.find((item: any) => item.id === queryProjectId)?.id || projects.value[0]?.id
    if (projectId.value) {
      const tasksResponse = await api.training_tasks.getList({ project_id: projectId.value, page_size: 200 }).catch(() => ({ data: { items: [] } }))
      trainingTasks.value = tasksResponse.data.items || []
    }
    const queryTaskId = Number(route.query.task_id)
    currentTaskId.value = trainingTasks.value.find((item: any) => item.id === queryTaskId)?.id
  } finally {
    projectsLoading.value = false
  }
}

const loadModels = async () => {
  if (!projectId.value) {
    models.value = []
    return
  }
  loading.value = true
  try {
    const response = await api.models.getRegistrations({ project_id: projectId.value, page_size: 100 })
    models.value = response.data.items
  } finally {
    loading.value = false
  }
}

const handleProjectChange = async () => {
  if (projectId.value) {
    const tasksResponse = await api.training_tasks.getList({ project_id: projectId.value, page_size: 200 }).catch(() => ({ data: { items: [] } }))
    trainingTasks.value = tasksResponse.data.items || []
    currentTaskId.value = undefined
  } else {
    trainingTasks.value = []
    currentTaskId.value = undefined
  }
  router.replace({ path: '/analysis/model-scoring', query: projectId.value ? { project_id: String(projectId.value) } : {} })
  await loadModels()
}

const openTraining = () => {
  if (!projectId.value) return
  router.push({
    path: '/training',
    query: {
      project_id: String(projectId.value),
      ...(currentTaskId.value ? { task_id: String(currentTaskId.value) } : {}),
    },
  })
}

const openTrainingReport = () => {
  if (!projectId.value || !currentTaskId.value) return
  router.push({
    path: '/analysis/training-report',
    query: {
      project_id: String(projectId.value),
      task_id: String(currentTaskId.value),
    },
  })
}

const openApproval = () => {
  if (!projectId.value) return
  router.push({
    path: '/releases/approval',
    query: { project_id: String(projectId.value) },
  })
}

const runScore = async (row: any) => {
  scoreSubmittingId.value = row.id
  try {
    const response = await api.models.createScore(row.id)
    const status = response.data?.status
    ElMessage.success(status === 'completed' ? '模型评分已完成' : '评分任务已提交')
    await loadModels()
  } finally {
    scoreSubmittingId.value = null
  }
}

const openScoreDetail = async (row: any) => {
  detailVisible.value = true
  detailLoading.value = true
  detailData.value = null
  try {
    const response = await api.models.getLatestScore(row.id)
    detailData.value = response.data
  } finally {
    detailLoading.value = false
  }
}

const startPolling = () => {
  if (pollTimer !== null) return
  pollTimer = window.setInterval(() => {
    void loadModels()
  }, 5000)
}

const stopPolling = () => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
}

watch(hasActiveScores, (active) => {
  if (active) startPolling()
  else stopPolling()
}, { immediate: true })

onMounted(async () => {
  await loadProjects()
  await loadModels()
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
  grid-template-columns: minmax(240px, 360px);
  gap: 16px;
}

.toolbar-item {
  margin-bottom: 0;
}

.toolbar-hint {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.detail-wrap {
  min-height: 240px;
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

.tag-grid {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
