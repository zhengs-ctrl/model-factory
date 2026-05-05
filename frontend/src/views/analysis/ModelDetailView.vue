<template>
  <div class="model-detail-view">
    <PageHeader title="模型详情" subtitle="查看注册模型、评分结果和状态流转" />

    <WorkflowContextPanel
      eyebrow="Lifecycle"
      title="模型流转围绕当前项目展开"
      description="这里集中查看注册后的模型状态、评分、发布审批入口和回到训练链路的跳转，不再把模型详情做成脱离项目上下文的独立页。"
      :items="detailContextItems"
    >
      <el-button :disabled="!selectedProjectId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!selectedProjectId" @click="openTestingPage">模型测试</el-button>
      <el-button :disabled="!selectedProjectId" @click="openScoringPage">模型评分</el-button>
      <el-button :disabled="!selectedProjectId" @click="openApproval">模型审批</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="模型列表" :loading="loading">
      <template #headerExtra>
        <el-select
          v-model="selectedProjectId"
          clearable
          filterable
          placeholder="按项目筛选"
          style="width: 220px"
          @change="handleProjectFilterChange"
        >
          <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
        </el-select>
      </template>

      <el-table :data="filteredModels" empty-text="暂无模型" @row-click="selectModel">
        <el-table-column prop="name" label="名称" min-width="180" />
        <el-table-column label="所属项目" min-width="160">
          <template #default="{ row }">{{ projectNameById(row.project_id) }}</template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="status" label="状态" width="120" />
        <el-table-column label="mAP50" width="100">
          <template #default="{ row }">{{ row.map50 ?? '-' }}</template>
        </el-table-column>
        <el-table-column label="更新时间" min-width="180">
          <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <SectionPanel v-if="selectedModel" title="当前模型" class="mt-16">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="项目">{{ projectNameById(selectedModel.project_id) }}</el-descriptions-item>
        <el-descriptions-item label="模型名称">{{ selectedModel.name }}</el-descriptions-item>
        <el-descriptions-item label="版本">{{ selectedModel.version }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ selectedModel.status }}</el-descriptions-item>
        <el-descriptions-item label="Trial">{{ selectedModel.trial_id }}</el-descriptions-item>
        <el-descriptions-item label="基础模型">{{ selectedModel.base_model || '-' }}</el-descriptions-item>
        <el-descriptions-item label="mAP50">{{ selectedModel.map50 ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="评分状态">{{ scoreStatusLabel(selectedModel.latest_score_summary?.status) }}</el-descriptions-item>
        <el-descriptions-item label="综合分">{{ formatScore(selectedModel.latest_score_summary?.total_score) }}</el-descriptions-item>
        <el-descriptions-item label="精度分">{{ formatScore(selectedModel.latest_score_summary?.accuracy_score) }}</el-descriptions-item>
        <el-descriptions-item label="工程分">{{ formatScore(selectedModel.latest_score_summary?.engineering_score) }}</el-descriptions-item>
        <el-descriptions-item label="权重">{{ selectedModel.weight_path || '-' }}</el-descriptions-item>
        <el-descriptions-item label="最近评分时间">{{ formatDateTime(selectedModel.latest_score_summary?.updated_at) }}</el-descriptions-item>
        <el-descriptions-item label="标签" :span="2">{{ (selectedModel.tags || []).join(', ') || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ selectedModel.notes || '-' }}</el-descriptions-item>
      </el-descriptions>

      <div class="actions">
        <el-button :loading="scoreSubmitting" @click="createScore">{{ selectedModel.latest_score_summary ? '重新评分' : '发起评分' }}</el-button>
        <el-button :disabled="!selectedModel.latest_score_summary" @click="openScoringPage">查看评分详情</el-button>
        <el-button :disabled="selectedModel.status !== 'testing'" @click="updateStatus('verified')">标记为 verified</el-button>
        <el-button :disabled="selectedModel.status !== 'verified'" type="primary" @click="createRelease">提交发布审批</el-button>
        <el-button :disabled="!['verified', 'deployed'].includes(selectedModel.status)" type="danger" @click="updateStatus('deprecated')">废弃</el-button>
      </div>
    </SectionPanel>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const scoreSubmitting = ref(false)
const projects = ref<any[]>([])
const models = ref<any[]>([])
const selectedProjectId = ref<number | undefined>()
const selectedModel = ref<any | null>(null)

const filteredModels = computed(() =>
  models.value.filter((item) => !selectedProjectId.value || item.project_id === selectedProjectId.value),
)

const detailContextItems = computed(() => [
  { label: '当前项目', value: selectedProjectId.value ? projectNameById(selectedProjectId.value) : '全部项目' },
  { label: '模型数量', value: filteredModels.value.length || 0 },
  { label: '当前模型', value: selectedModel.value?.name ? `${selectedModel.value.name} / ${selectedModel.value.version}` : '未选择' },
  { label: '当前状态', value: selectedModel.value?.status || '-' },
])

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

const projectNameById = (projectId?: number) =>
  projects.value.find((item) => item.id === projectId)?.name || `项目 #${projectId || '-'}`

const syncRoute = () => {
  router.replace({
    path: '/analysis/model-detail',
    query: {
      ...(selectedModel.value?.id ? { id: String(selectedModel.value.id) } : {}),
      ...(selectedProjectId.value ? { project_id: String(selectedProjectId.value) } : {}),
    },
  })
}

const loadModels = async () => {
  loading.value = true
  try {
    const [modelResponse, projectResponse] = await Promise.all([
      api.models.getRegistrations({ page_size: 100 }),
      api.project.getList({ page_size: 100 }),
    ])
    models.value = modelResponse.data.items || []
    projects.value = projectResponse.data.items || []
    const queryProjectId = Number(route.query.project_id)
    selectedProjectId.value = projects.value.find((item) => item.id === queryProjectId)?.id
    const queryId = Number(route.query.id)
    const nextSelected = filteredModels.value.find((item) => item.id === queryId) || filteredModels.value[0] || null
    selectedModel.value = nextSelected
  } finally {
    loading.value = false
  }
}

const selectModel = (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  selectedModel.value = row
  selectedProjectId.value = row.project_id
  syncRoute()
}

const handleProjectFilterChange = () => {
  selectedModel.value = filteredModels.value[0] || null
  syncRoute()
}

const updateStatus = async (status: string) => {
  if (!selectedModel.value) return
  await api.models.updateStatus(selectedModel.value.id, { status })
  await loadModels()
  ElMessage.success(`模型状态已更新为 ${status}`)
}

const createRelease = async () => {
  if (!selectedModel.value) return
  await api.releases.create({
    project_id: selectedModel.value.project_id,
    model_registration_id: selectedModel.value.id,
    version: selectedModel.value.version,
    notes: selectedModel.value.notes || '',
  })
  ElMessage.success('已提交发布审批')
  openApproval()
}

const createScore = async () => {
  if (!selectedModel.value) return
  scoreSubmitting.value = true
  try {
    const response = await api.models.createScore(selectedModel.value.id)
    ElMessage.success(response.data?.status === 'completed' ? '模型评分已完成' : '评分任务已提交')
    await loadModels()
  } finally {
    scoreSubmitting.value = false
  }
}

const openTraining = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/training',
    query: { project_id: String(selectedProjectId.value) },
  })
}

const openScoringPage = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/model-testing',
    query: { project_id: String(selectedProjectId.value), tab: 'scoring' },
  })
}

const openTestingPage = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/model-testing',
    query: { project_id: String(selectedProjectId.value) },
  })
}

const openApproval = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/releases/approval',
    query: { project_id: String(selectedProjectId.value) },
  })
}

onMounted(loadModels)
</script>

<style scoped>
.mt-16 {
  margin-top: 16px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 16px;
}
</style>
