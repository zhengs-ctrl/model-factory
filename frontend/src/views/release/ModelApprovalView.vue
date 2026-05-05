<template>
  <div class="model-approval-view">
    <PageHeader title="模型审批" subtitle="处理发布申请，并保持项目链路上下文" />

    <WorkflowContextPanel
      eyebrow="Approval"
      title="审批页是模型流转的最后一环"
      description="这里展示待审批发布申请，并保留项目过滤，便于从训练和评分结果直接进入审批，而不是在全局列表里重新查找。"
      :items="approvalContextItems"
    >
      <el-button :disabled="!selectedProjectId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!selectedProjectId" @click="openScoring">模型评分</el-button>
      <el-button :disabled="!selectedProjectId" @click="openModelDetail">模型流转详情</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="发布申请" :loading="loading">
      <template #headerExtra>
        <el-select
          v-model="selectedProjectId"
          clearable
          filterable
          placeholder="按项目筛选"
          style="width: 220px"
          @change="syncRoute"
        >
          <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
        </el-select>
      </template>

      <el-table :data="filteredReleases" empty-text="暂无申请">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column label="所属项目" min-width="160">
          <template #default="{ row }">{{ projectNameByRegistration(row.model_registration_id) }}</template>
        </el-table-column>
        <el-table-column label="模型" min-width="180">
          <template #default="{ row }">{{ registrationMap[row.model_registration_id]?.name || `#${row.model_registration_id}` }}</template>
        </el-table-column>
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="status" label="状态" width="120" />
        <el-table-column label="评分状态" width="120">
          <template #default="{ row }">{{ scoreStatusLabel(registrationMap[row.model_registration_id]?.latest_score_summary?.status) }}</template>
        </el-table-column>
        <el-table-column label="综合分" width="100">
          <template #default="{ row }">{{ formatScore(registrationMap[row.model_registration_id]?.latest_score_summary?.total_score) }}</template>
        </el-table-column>
        <el-table-column prop="requester" label="申请人" width="120" />
        <el-table-column prop="notes" label="说明" min-width="200" show-overflow-tooltip />
        <el-table-column label="创建时间" min-width="180">
          <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column width="200">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" text type="primary" @click="approve(row.id)">通过</el-button>
            <el-button v-if="row.status === 'pending'" text type="danger" @click="reject(row.id)">驳回</el-button>
          </template>
        </el-table-column>
      </el-table>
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

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const releases = ref<any[]>([])
const registrations = ref<any[]>([])
const projects = ref<any[]>([])
const selectedProjectId = ref<number | undefined>()

const registrationMap = computed(() =>
  registrations.value.reduce((acc: Record<number, any>, item: any) => {
    acc[item.id] = item
    return acc
  }, {}),
)

const filteredReleases = computed(() =>
  releases.value.filter((release) => {
    if (!selectedProjectId.value) return true
    return registrationMap.value[release.model_registration_id]?.project_id === selectedProjectId.value
  }),
)

const approvalContextItems = computed(() => [
  { label: '当前项目', value: selectedProjectId.value ? projectNameById(selectedProjectId.value) : '全部项目' },
  { label: '待审批申请', value: filteredReleases.value.filter((item) => item.status === 'pending').length || 0 },
  { label: '全部申请', value: filteredReleases.value.length || 0 },
  { label: '模型流转范围', value: '注册后发布审批' },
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

const projectNameByRegistration = (registrationId: number) => {
  const registration = registrationMap.value[registrationId]
  return projectNameById(registration?.project_id)
}

const syncRoute = () => {
  router.replace({
    path: '/releases/approval',
    query: {
      ...(selectedProjectId.value ? { project_id: String(selectedProjectId.value) } : {}),
    },
  })
}

const loadReleases = async () => {
  loading.value = true
  try {
    const [releaseResponse, registrationResponse, projectResponse] = await Promise.all([
      api.releases.getList({ page_size: 100 }),
      api.models.getRegistrations({ page_size: 100 }),
      api.project.getList({ page_size: 100 }),
    ])
    releases.value = releaseResponse.data.items || []
    registrations.value = registrationResponse.data.items || []
    projects.value = projectResponse.data.items || []
    const queryProjectId = Number(route.query.project_id)
    selectedProjectId.value = projects.value.find((item) => item.id === queryProjectId)?.id
  } finally {
    loading.value = false
  }
}

const approve = async (releaseId: number) => {
  await api.releases.approve(String(releaseId), { review_notes: 'Approved in UI' })
  ElMessage.success('审批通过')
  await loadReleases()
}

const reject = async (releaseId: number) => {
  await api.releases.reject(String(releaseId), { review_notes: 'Rejected in UI' })
  ElMessage.success('审批已驳回')
  await loadReleases()
}

const openTraining = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/training',
    query: { project_id: String(selectedProjectId.value) },
  })
}

const openScoring = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/model-testing',
    query: { project_id: String(selectedProjectId.value), tab: 'scoring' },
  })
}

const openModelDetail = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/analysis/model-detail',
    query: { project_id: String(selectedProjectId.value) },
  })
}

onMounted(loadReleases)
</script>
