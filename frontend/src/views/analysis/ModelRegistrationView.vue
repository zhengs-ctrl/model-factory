<template>
  <div class="model-registration-view">
    <PageHeader title="模型注册" subtitle="把训练产物登记为可评分、可审批、可发布的模型版本" />

    <WorkflowContextPanel
      eyebrow="Registration"
      title="从当前项目的训练产物继续做模型流转"
      description="模型注册页不再是独立孤岛。默认按项目来源查看待注册权重，注册后可以继续进入评分、状态流转和审批。"
      :items="registrationContextItems"
    >
      <el-button :disabled="!selectedProjectId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!selectedProjectId" @click="openScoring">模型评分</el-button>
      <el-button :disabled="!selectedProjectId" @click="openApproval">模型审批</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="待注册产物" :loading="loading">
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

      <el-table :data="filteredArtifacts" empty-text="暂无训练产物">
        <el-table-column prop="name" label="产物" min-width="170" />
        <el-table-column label="所属项目" min-width="170" show-overflow-tooltip>
          <template #default="{ row }">{{ projectNameById(row.project_id) }}</template>
        </el-table-column>
        <el-table-column prop="trial_id" label="Trial ID" width="100" />
        <el-table-column prop="file_type" label="类型" width="90" />
        <el-table-column label="大小" width="120">
          <template #default="{ row }">{{ formatBytes(row.file_size) }}</template>
        </el-table-column>
        <el-table-column label="mAP50" width="100">
          <template #default="{ row }">{{ row.map50 ?? '-' }}</template>
        </el-table-column>
        <el-table-column width="220">
          <template #default="{ row }">
            <el-button text @click="openTraining(row.project_id)">返回训练</el-button>
            <el-button text type="primary" @click="openRegisterDialog(row)">注册</el-button>
          </template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <el-dialog v-model="dialogVisible" title="注册模型" width="560px">
      <el-form label-position="top">
        <el-form-item label="所属项目">
          <el-input :model-value="projectNameById(form.project_id)" disabled />
        </el-form-item>
        <el-form-item label="模型名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="form.version" />
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="form.tags" multiple allow-create filterable default-first-option style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="form.notes" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="registerModel">注册</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatBytes } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const artifacts = ref<any[]>([])
const projects = ref<any[]>([])
const activeArtifact = ref<any | null>(null)
const selectedProjectId = ref<number | undefined>()
const form = reactive({
  project_id: 0,
  name: '',
  version: 'v1.0.0',
  tags: [] as string[],
  notes: '',
})

const filteredArtifacts = computed(() =>
  artifacts.value.filter((item) => !selectedProjectId.value || item.project_id === selectedProjectId.value),
)

const registrationContextItems = computed(() => [
  { label: '当前项目', value: selectedProjectId.value ? projectNameById(selectedProjectId.value) : '全部项目' },
  { label: '待注册权重', value: filteredArtifacts.value.length || 0 },
  { label: '全部产物', value: artifacts.value.length || 0 },
  { label: '默认范围', value: '按项目聚合' },
])

const projectNameById = (projectId?: number) =>
  projects.value.find((item) => item.id === projectId)?.name || `项目 #${projectId || '-'}`

const syncRoute = () => {
  router.replace({
    path: '/analysis/model-registration',
    query: {
      ...(selectedProjectId.value ? { project_id: String(selectedProjectId.value) } : {}),
    },
  })
}

const loadArtifacts = async () => {
  loading.value = true
  try {
    const [artifactResponse, projectResponse] = await Promise.all([
      api.models.getArtifacts({ page_size: 100 }),
      api.project.getList({ page_size: 100 }),
    ])
    artifacts.value = (artifactResponse.data.items || []).filter((item: any) => item.file_type === 'pt')
    projects.value = projectResponse.data.items || []
    const queryProjectId = Number(route.query.project_id)
    selectedProjectId.value = projects.value.find((item: any) => item.id === queryProjectId)?.id
  } finally {
    loading.value = false
  }
}

const openRegisterDialog = (artifact: any) => {
  activeArtifact.value = artifact
  form.project_id = artifact.project_id
  form.name = artifact.name.replace(/\.pt$/i, '') || `model-${artifact.id}`
  form.version = `v1.0.${artifact.trial_id}`
  form.tags = []
  form.notes = ''
  dialogVisible.value = true
}

const registerModel = async () => {
  if (!activeArtifact.value || !form.name.trim() || !form.version.trim()) {
    ElMessage.warning('请填写完整的模型信息')
    return
  }
  submitting.value = true
  try {
    const response = await api.models.register({
      project_id: form.project_id,
      artifact_id: activeArtifact.value.id,
      name: form.name,
      version: form.version,
      tags: form.tags,
      notes: form.notes,
    })
    dialogVisible.value = false
    ElMessage.success('模型已注册')
    router.push({
      path: '/analysis/model-detail',
      query: { id: response.data.id, project_id: String(form.project_id) },
    })
  } finally {
    submitting.value = false
  }
}

const openTraining = (projectId = selectedProjectId.value) => {
  if (!projectId) return
  router.push({
    path: '/training',
    query: { project_id: String(projectId) },
  })
}

const openScoring = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/model-testing',
    query: { project_id: String(selectedProjectId.value), tab: 'scoring' },
  })
}

const openApproval = () => {
  if (!selectedProjectId.value) return
  router.push({
    path: '/releases/approval',
    query: { project_id: String(selectedProjectId.value) },
  })
}

onMounted(loadArtifacts)
</script>
