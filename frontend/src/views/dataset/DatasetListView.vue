<template>
  <div class="dataset-center-view">
    <PageHeader
      eyebrow="Data Center"
      :title="pageTitle"
      :subtitle="pageSubtitle"
      :description="pageDescription"
    >
      <template #actions>
        <el-button v-if="routeProjectId" @click="backToProjects">返回项目分类</el-button>
        <el-button v-if="routeProjectId" :disabled="!routeProjectId" @click="goToProject">进入项目</el-button>
        <el-button v-if="routeProjectId" :disabled="!routeProjectId" @click="goToTraining">进入训练</el-button>
        <el-button type="primary" @click="openCreateDialog">新建数据集</el-button>
      </template>
    </PageHeader>

    <template v-if="!routeProjectId">
      <SectionPanel title="按项目分类" :loading="loading">
        <template #headerExtra>
          <div class="project-center-toolbar">
            <el-input
              v-model="projectKeyword"
              placeholder="搜索项目名称"
              clearable
              style="width: 240px"
            />
          </div>
        </template>

        <div class="project-card-grid">
          <button
            v-for="item in filteredProjectOverview"
            :key="`project-${item.project_id}`"
            class="project-card"
            type="button"
            @click="openProjectData(item.project_id)"
          >
            <div class="project-card__header">
              <div>
                <div class="project-card__title">{{ item.project_name }}</div>
                <div class="project-card__subtitle">{{ item.task_type || '未设置任务类型' }}</div>
              </div>
              <span :class="['status-pill', item.status === 'active' ? 'status-pill--success' : 'status-pill--muted']">
                {{ item.status || 'unknown' }}
              </span>
            </div>

            <div class="project-card__stats">
              <div class="project-stat">
                <span>数据集</span>
                <strong>{{ item.dataset_count }}</strong>
              </div>
              <div class="project-stat">
                <span>版本</span>
                <strong>{{ item.version_count }}</strong>
              </div>
              <div class="project-stat">
                <span>图片</span>
                <strong>{{ formatCompact(item.total_images) }}</strong>
              </div>
              <div class="project-stat">
                <span>处理中</span>
                <strong>{{ item.processing_versions }}</strong>
              </div>
            </div>

            <div class="project-card__footer">
              <span>Train {{ formatCompact(item.train_images) }} / Val {{ formatCompact(item.val_images) }} / Test {{ formatCompact(item.test_images) }}</span>
              <span>{{ formatDateTime(item.updated_at) || '-' }}</span>
            </div>
          </button>

          <div v-if="!filteredProjectOverview.length" class="empty-state">
            暂无匹配项目
          </div>
        </div>
      </SectionPanel>
    </template>

    <template v-else>
      <SectionPanel :title="selectedDataset ? `${selectedDataset.name} · 数据详情` : '数据详情'" :loading="loading || detailLoading">
        <template #headerExtra>
          <div class="dataset-toolbar dataset-toolbar--detail">
            <el-select
              :model-value="selectedDataset?.id"
              placeholder="选择数据集"
              style="width: 260px"
              :disabled="!currentProjectDetail?.datasets?.length"
              @change="openDatasetDetail"
            >
              <el-option
                v-for="dataset in currentProjectDetail?.datasets || []"
                :key="dataset.id"
                :label="dataset.name"
                :value="dataset.id"
              />
            </el-select>
            <el-button text @click="backToProjects">全部项目</el-button>
            <el-button v-if="selectedDataset" text @click="openVersionDialog(selectedDataset)">新版本</el-button>
            <el-button v-if="selectedDataset" text @click="openUploadDialog(selectedDataset, selectedVersion || undefined)">上传压缩包</el-button>
            <el-button v-if="selectedDataset" text type="primary" @click="runQc(selectedDataset, selectedVersion || undefined)">运行 QC</el-button>
            <el-button v-if="selectedDataset && selectedVersion" type="primary" plain @click="openAnnotationViewer(selectedDataset, selectedVersion)">标注可视化</el-button>
            <el-button v-else text type="primary" @click="openCreateDialog">新建数据集</el-button>
          </div>
        </template>

            <div v-if="selectedDataset && selectedVersion" class="dataset-detail">
              <div class="version-switcher">
                <span>当前查看版本</span>
                <el-select
                  :model-value="selectedVersion.id"
                  placeholder="选择版本"
                  style="width: 220px"
                  @change="openVersionDetail"
                >
                  <el-option
                    v-for="version in selectedDataset.versions"
                    :key="version.id"
                    :label="formatVersionOptionLabel(version)"
                    :value="version.id"
                  />
                </el-select>
                <el-button
                  v-if="selectedDataset.current_version !== selectedVersion.version"
                  text
                  type="primary"
                  @click="setCurrentVersion(selectedDataset, selectedVersion)"
                >
                  设为当前版本
                </el-button>
              </div>

              <div class="dataset-detail__header">
                <div>
                  <h3>{{ selectedDataset.name }}</h3>
                  <p>{{ selectedDataset.description || '当前数据集暂无描述。' }}</p>
                </div>
                <div class="dataset-detail__badges">
                  <span class="soft-badge">当前版本 {{ selectedDataset.current_version || '-' }}</span>
                  <span class="soft-badge">正在查看 {{ selectedVersion.version }}</span>
                  <span class="soft-badge soft-badge--muted">最新状态 {{ formatVersionStatus(selectedVersion.status) }}</span>
                </div>
              </div>

              <div class="stats-grid">
                <div class="stat-block">
                  <span>总图片</span>
                  <strong>{{ selectedVersion.total_images || 0 }}</strong>
                </div>
                <div class="stat-block">
                  <span>Train / Val / Test</span>
                  <strong>{{ selectedVersion.train_images || 0 }} / {{ selectedVersion.val_images || 0 }} / {{ selectedVersion.test_images || 0 }}</strong>
                </div>
                <div class="stat-block">
                  <span>标注数</span>
                  <strong>{{ selectedVersion.total_annotations || 0 }}</strong>
                </div>
                <div class="stat-block">
                  <span>类别数</span>
                  <strong>{{ selectedVersion.class_count || 0 }}</strong>
                </div>
                <div class="stat-block">
                  <span>文件大小</span>
                  <strong>{{ formatBytes(selectedVersion.size_bytes || 0) }}</strong>
                </div>
                <div class="stat-block">
                  <span>最新 QC</span>
                  <strong>{{ selectedVersion.latest_qc_status || '未运行' }}</strong>
                </div>
              </div>

              <div class="distribution-panel">
                <div class="distribution-panel__title">类别分布</div>
                <div v-if="classDistributionEntries.length" class="distribution-tags">
                  <span
                    v-for="item in classDistributionEntries"
                    :key="`class-${item.name}`"
                    class="distribution-tag"
                  >
                    {{ item.name }} · {{ item.count }}
                  </span>
                </div>
                <div v-else class="hint-text">当前版本还没有类别分布数据。</div>
              </div>

              <el-table :data="selectedDataset.versions" empty-text="暂无版本" class="version-table">
                <el-table-column prop="version" label="版本" width="100" />
                <el-table-column label="标记" width="130">
                  <template #default="{ row }">
                    <div class="version-tags">
                      <span v-if="row.version === selectedDataset.current_version" class="soft-badge">当前</span>
                      <span v-if="row.id === selectedVersion.id" class="soft-badge soft-badge--muted">查看中</span>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="110">
                  <template #default="{ row }">{{ formatVersionStatus(row.status) }}</template>
                </el-table-column>
                <el-table-column label="图片" width="90">
                  <template #default="{ row }">{{ row.total_images || 0 }}</template>
                </el-table-column>
                <el-table-column label="Train / Val / Test" min-width="160">
                  <template #default="{ row }">{{ row.train_images || 0 }} / {{ row.val_images || 0 }} / {{ row.test_images || 0 }}</template>
                </el-table-column>
                <el-table-column label="标注" width="90">
                  <template #default="{ row }">{{ row.total_annotations || 0 }}</template>
                </el-table-column>
                <el-table-column label="QC" width="110">
                  <template #default="{ row }">{{ row.latest_qc_status || '-' }}</template>
                </el-table-column>
                <el-table-column label="创建时间" min-width="160">
                  <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
                </el-table-column>
                <el-table-column width="340" fixed="right">
                  <template #default="{ row }">
                    <el-button text type="primary" @click="openVersionDetail(row.id)">查看</el-button>
                    <el-button text :disabled="row.version === selectedDataset.current_version" @click="setCurrentVersion(selectedDataset, row)">设为当前</el-button>
                    <el-button text @click="openUploadDialog(selectedDataset, row)">上传</el-button>
                    <el-button text @click="runQc(selectedDataset, row)">QC</el-button>
                    <el-button text @click="openAnnotationViewer(selectedDataset, row)">可视化</el-button>
                    <el-button text type="danger" @click="deleteDatasetVersion(selectedDataset, row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div v-else class="empty-state empty-state--detail">
              当前项目暂无数据集，请先创建数据集。
            </div>
      </SectionPanel>

      <SectionPanel title="最近 QC 记录" class="mt-16" :loading="loading || detailLoading">
        <el-table :data="currentProjectDetail?.recent_qc_records || []" empty-text="当前项目暂无 QC 记录">
          <el-table-column prop="dataset_name" label="数据集" min-width="160" show-overflow-tooltip />
          <el-table-column prop="version" label="版本" width="90" />
          <el-table-column prop="status" label="状态" width="100" />
          <el-table-column prop="score" label="得分" width="80" />
          <el-table-column prop="total_images" label="图片数" width="90" />
          <el-table-column label="完成时间" min-width="160">
            <template #default="{ row }">{{ formatDateTime(row.finished_at || row.created_at) }}</template>
          </el-table-column>
        </el-table>
      </SectionPanel>
    </template>

    <el-dialog v-model="createDialogVisible" title="新建数据集" width="520px">
      <el-form label-position="top">
        <el-form-item label="所属项目">
          <el-select v-model="datasetForm.project_id" style="width: 100%">
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="datasetForm.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="datasetForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="createDataset">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import { formatDateTime } from '@/utils/format'
import { useDatasetUploadStore } from '@/stores/datasetUpload'
import { buildProjectDatasetCenterLocation, buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation } from '@/utils/projectRoutes'

interface ProjectOption {
  id: number
  name: string
}

interface DatasetCenterProjectOverviewItem {
  project_id: number
  project_name: string
  task_type: string
  status: string
  dataset_count: number
  version_count: number
  total_images: number
  train_images: number
  val_images: number
  test_images: number
  processing_versions: number
  failed_versions: number
  updated_at?: string | null
}

interface DatasetCenterVersionItem {
  id: number
  dataset_id: number
  version: string
  status: string
  total_images: number
  train_images: number
  val_images: number
  test_images: number
  total_annotations: number
  class_count: number
  class_distribution: Record<string, number>
  size_bytes: number
  created_at: string
  latest_qc_status: string
  latest_qc_score?: number | null
}

interface DatasetCenterDatasetItem {
  id: number
  project_id: number
  name: string
  description: string
  current_version: string
  status: string
  versions_count: number
  latest_version_status: string
  latest_total_images: number
  latest_train_images: number
  latest_val_images: number
  latest_test_images: number
  latest_total_annotations: number
  latest_class_count: number
  updated_at: string
  versions: DatasetCenterVersionItem[]
}

interface DatasetCenterQcRecordItem {
  id: number
  dataset_id: number
  dataset_name: string
  dataset_version_id: number
  version: string
  status: string
  score: number
  total_images: number
  missing_annotations: number
  empty_images: number
  invalid_labels: number
  issues: Array<Record<string, any>>
  created_at: string
  finished_at?: string | null
}

interface DatasetCenterProjectDetailResponse {
  project: {
    id: number
    name: string
    description: string
    task_type: string
    status: string
    updated_at?: string | null
  }
  summary: {
    dataset_count: number
    version_count: number
    total_images: number
    train_images: number
    val_images: number
    test_images: number
    total_annotations: number
    class_count: number
    processing_versions: number
    failed_versions: number
    qc_completed_count: number
  }
  datasets: DatasetCenterDatasetItem[]
  recent_qc_records: DatasetCenterQcRecordItem[]
}

const route = useRoute()
const router = useRouter()
const uploadStore = useDatasetUploadStore()
const loading = ref(false)
const detailLoading = ref(false)
const submitting = ref(false)
const createDialogVisible = ref(false)
const projectKeyword = ref('')
const projects = ref<ProjectOption[]>([])
const projectOverview = ref<DatasetCenterProjectOverviewItem[]>([])
const currentProjectDetail = ref<DatasetCenterProjectDetailResponse | null>(null)

const datasetForm = reactive({
  project_id: undefined as number | undefined,
  name: '',
  description: '',
})

const VERSION_STATUS_MAP: Record<string, string> = {
  active: '可用',
  uploading: '接收上传',
  extracting: '解压中',
  validating: '校验中',
  syncing: '同步中',
  uploaded: '已上传',
  valid: '质检完成',
  failed: '处理失败',
}

const parsePositiveNumber = (value: unknown): number | undefined => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

const routeProjectId = computed(() => parsePositiveNumber(route.query.project_id))
const routeDatasetId = computed(() => parsePositiveNumber(route.query.dataset_id))
const routeVersionId = computed(() => parsePositiveNumber(route.query.version_id))

const pageTitle = computed(() => routeProjectId.value ? `${currentProjectDetail.value?.project?.name || `项目 #${routeProjectId.value}`} · 数据中心` : '数据中心')
const pageSubtitle = computed(() => routeProjectId.value ? '在当前项目下查看数据集内容、版本状态和详细统计' : '按项目分类查看数据集、版本、QC 和数据统计')
const pageDescription = computed(() => routeProjectId.value
  ? '数据资产统一归口到数据中心管理。当前页面聚合项目汇总、数据集详情、版本级统计和 QC 记录。'
  : '先选择项目，再进入对应项目的数据详情。这样数据资产的归属、版本和质量状态都更清晰。')

const filteredProjectOverview = computed(() => {
  const keyword = projectKeyword.value.trim().toLowerCase()
  if (!keyword) return projectOverview.value
  return projectOverview.value.filter((item) => item.project_name.toLowerCase().includes(keyword))
})

const selectedDataset = computed<DatasetCenterDatasetItem | null>(() => {
  const datasets = currentProjectDetail.value?.datasets || []
  if (!datasets.length) return null
  return datasets.find((item) => item.id === routeDatasetId.value) || datasets[0]
})

const selectedVersion = computed<DatasetCenterVersionItem | null>(() => {
  const versions = selectedDataset.value?.versions || []
  if (!versions.length) return null
  return versions.find((item) => item.id === routeVersionId.value) || versions[0]
})

const classDistributionEntries = computed(() => {
  const distribution = selectedVersion.value?.class_distribution || {}
  return Object.entries(distribution)
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count)
})

const formatVersionStatus = (status?: string) => {
  if (!status) return '-'
  return VERSION_STATUS_MAP[status] || status
}

const formatVersionOptionLabel = (version: DatasetCenterVersionItem) => {
  const flags = []
  if (version.version === selectedDataset.value?.current_version) flags.push('当前')
  flags.push(formatVersionStatus(version.status))
  return `${version.version} · ${flags.join(' · ')}`
}

const formatBytes = (value: number) => {
  if (!value) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let current = value
  let index = 0
  while (current >= 1024 && index < units.length - 1) {
    current /= 1024
    index += 1
  }
  return `${current.toFixed(current >= 100 || index === 0 ? 0 : 1)} ${units[index]}`
}

const formatCompact = (value: number) => {
  if (value >= 100000000) return `${(value / 100000000).toFixed(1)}亿`
  if (value >= 10000) return `${(value / 10000).toFixed(1)}万`
  if (value >= 1000) return `${(value / 1000).toFixed(1)}k`
  return String(value || 0)
}

const resetDatasetForm = () => {
  datasetForm.project_id = routeProjectId.value ?? undefined
  datasetForm.name = ''
  datasetForm.description = ''
}

const loadPageData = async () => {
  loading.value = true
  try {
    const [projectRes, overviewRes] = await Promise.all([
      api.project.getList({ page_size: 100 }),
      api.dataset.getProjectOverview(),
    ])
    projects.value = projectRes.data.items || []
    projectOverview.value = overviewRes.data || []
  } finally {
    loading.value = false
  }

  if (!routeProjectId.value) {
    currentProjectDetail.value = null
    return
  }

  detailLoading.value = true
  try {
    const response = await api.dataset.getProjectDetail(routeProjectId.value)
    currentProjectDetail.value = response.data
  } finally {
    detailLoading.value = false
  }
}

const backToProjects = () => {
  router.push('/datasets')
}

const openProjectData = (projectId: number) => {
  router.push(buildProjectDatasetCenterLocation(projectId))
}

const openDatasetDetail = (datasetId: number) => {
  if (!routeProjectId.value) return
  router.replace(buildProjectDatasetCenterLocation(routeProjectId.value, { dataset_id: datasetId }))
}

const openVersionDetail = (versionId: number) => {
  if (!routeProjectId.value || !selectedDataset.value) return
  router.replace(buildProjectDatasetCenterLocation(routeProjectId.value, {
    dataset_id: selectedDataset.value.id,
    version_id: versionId,
  }))
}

const openAnnotationViewer = (dataset: DatasetCenterDatasetItem, version: DatasetCenterVersionItem) => {
  if (!routeProjectId.value) return
  router.push({
    path: '/datasets/annotations',
    query: {
      project_id: routeProjectId.value,
      dataset_id: dataset.id,
      version_id: version.id,
      split: version.val_images ? 'val' : 'train',
    },
  })
}

const resolveTargetVersion = async (dataset: DatasetCenterDatasetItem, version?: DatasetCenterVersionItem | null) => {
  if (version) return version
  if (selectedDataset.value?.id === dataset.id && selectedVersion.value) return selectedVersion.value
  if (dataset.versions?.length) return dataset.versions[0]
  const versionsRes = await api.dataset.getVersions(String(dataset.id))
  return versionsRes.data[0] || null
}

const openCreateDialog = () => {
  resetDatasetForm()
  createDialogVisible.value = true
}

const createDataset = async () => {
  if (!datasetForm.project_id || !datasetForm.name.trim()) {
    ElMessage.warning('请选择项目并填写名称')
    return
  }
  submitting.value = true
  try {
    await api.dataset.create(datasetForm)
    createDialogVisible.value = false
    await loadPageData()
    ElMessage.success('数据集已创建')
    if (routeProjectId.value !== datasetForm.project_id) {
      router.push(buildProjectDatasetCenterLocation(datasetForm.project_id))
    }
    resetDatasetForm()
  } finally {
    submitting.value = false
  }
}

const openVersionDialog = async (dataset: DatasetCenterDatasetItem) => {
  const response = await api.dataset.createVersion(String(dataset.id), {})
  await loadPageData()
  ElMessage.success('新版本已创建')
  if (routeProjectId.value) {
    router.replace(buildProjectDatasetCenterLocation(routeProjectId.value, {
      dataset_id: dataset.id,
      version_id: response.data.id,
    }))
  }
}

const openUploadDialog = async (dataset: DatasetCenterDatasetItem, targetVersion?: DatasetCenterVersionItem | null) => {
  let version = await resolveTargetVersion(dataset, targetVersion)
  if (!version) {
    const response = await api.dataset.createVersion(String(dataset.id), {})
    ElMessage.success('已自动创建数据集版本，请继续上传')
    version = response.data
    await loadPageData()
  }
  if (!version) {
    ElMessage.warning('未找到可上传的数据集版本')
    return
  }
  const opened = uploadStore.setTask(
    { id: dataset.id, name: dataset.name },
    { id: version.id, version: version.version, status: version.status },
  )
  if (!opened) return
  if (!uploadStore.submitting) {
    uploadStore.setSelectedFile(null)
  }
}

const runQc = async (dataset: DatasetCenterDatasetItem, targetVersion?: DatasetCenterVersionItem | null) => {
  const version = await resolveTargetVersion(dataset, targetVersion)
  if (!version) {
    ElMessage.warning('请先创建版本')
    return
  }
  await api.dataset.triggerQc(String(dataset.id), version.id)
  await loadPageData()
  ElMessage.success('QC 已提交')
}

const setCurrentVersion = async (dataset: DatasetCenterDatasetItem, version: DatasetCenterVersionItem) => {
  await api.dataset.setCurrentVersion(dataset.id, version.id)
  await loadPageData()
  ElMessage.success(`当前版本已切换为 ${version.version}`)
}

const deleteDatasetVersion = async (dataset: DatasetCenterDatasetItem, version: DatasetCenterVersionItem) => {
  try {
    await ElMessageBox.confirm(
      `确定删除数据集 ${dataset.name} 的版本 ${version.version}？已被训练或测试使用的版本会被系统拒绝删除。`,
      '删除数据集版本',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
      },
    )
  } catch {
    return
  }
  try {
    await api.dataset.deleteVersion(dataset.id, version.id)
    await loadPageData()
    const remaining = selectedDataset.value?.versions || []
    const nextVersion = remaining.find((item) => item.id !== version.id)
    if (routeProjectId.value) {
      router.replace(buildProjectDatasetCenterLocation(routeProjectId.value, {
        dataset_id: dataset.id,
        ...(nextVersion ? { version_id: nextVersion.id } : {}),
      }))
    }
    ElMessage.success('数据集版本已删除')
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '删除数据集版本失败')
  }
}

const goToProject = () => {
  if (!routeProjectId.value) return
  router.push(buildProjectWorkspaceLocation(routeProjectId.value, 'overview'))
}

const goToTraining = () => {
  if (!routeProjectId.value) return
  router.push(buildProjectTrainingCenterLocation(routeProjectId.value))
}

watch(() => route.fullPath, () => {
  loadPageData().catch(() => undefined)
}, { immediate: true })

onMounted(() => {
  resetDatasetForm()
})
</script>

<style scoped>
.project-center-toolbar,
.dataset-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.dataset-toolbar--detail {
  justify-content: flex-end;
}

.project-card-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.project-card {
  display: flex;
  flex-direction: column;
  gap: 18px;
  padding: 20px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 22px;
  background:
    radial-gradient(circle at top right, rgba(21, 94, 239, 0.1), transparent 32%),
    linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(247, 250, 255, 0.9));
  cursor: pointer;
  text-align: left;
  transition:
    transform 180ms ease,
    border-color 180ms ease,
    box-shadow 180ms ease;
}

.project-card:hover {
  transform: translateY(-2px);
  border-color: rgba(21, 94, 239, 0.18);
  box-shadow: 0 22px 48px rgba(16, 35, 63, 0.1);
}

.project-card__header,
.project-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.project-card__title {
  color: #10233f;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.3;
}

.project-card__subtitle {
  margin-top: 6px;
  color: #6b7b92;
  font-size: 13px;
}

.project-card__stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.project-stat {
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(238, 243, 249, 0.86);
}

.project-stat span,
.stat-block span {
  display: block;
  color: #7d8ba1;
  font-size: 12px;
}

.project-stat strong,
.stat-block strong {
  display: block;
  margin-top: 8px;
  color: #10233f;
  font-size: 18px;
  line-height: 1.2;
}

.project-card__footer {
  color: #7d8ba1;
  font-size: 12px;
  line-height: 1.5;
}

.status-pill,
.soft-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
  font-size: 11px;
  font-weight: 600;
}

.status-pill--success {
  background: rgba(22, 163, 74, 0.1);
  color: #15803d;
}

.status-pill--muted,
.soft-badge--muted {
  background: rgba(148, 163, 184, 0.12);
  color: #64748b;
}

.dataset-detail {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.version-switcher,
.version-tags {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.version-switcher {
  justify-content: flex-end;
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(246, 249, 252, 0.9);
  color: #55657d;
  font-size: 13px;
}

.dataset-detail__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.dataset-detail__header h3 {
  margin: 0;
  color: #10233f;
  font-size: 22px;
  line-height: 1.2;
}

.dataset-detail__header p {
  margin: 10px 0 0;
  color: #55657d;
  line-height: 1.7;
}

.dataset-detail__badges {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.stat-block {
  padding: 16px;
  border-radius: 18px;
  background: rgba(243, 247, 252, 0.92);
  border: 1px solid rgba(15, 23, 42, 0.05);
}

.distribution-panel {
  padding: 16px 18px;
  border-radius: 18px;
  background: rgba(246, 249, 252, 0.9);
  border: 1px solid rgba(15, 23, 42, 0.06);
}

.distribution-panel__title {
  margin-bottom: 12px;
  color: #10233f;
  font-size: 14px;
  font-weight: 600;
}

.distribution-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.distribution-tag {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
  font-size: 12px;
}

.version-table {
  margin-top: 2px;
}

.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 220px;
  padding: 28px 16px;
  border: 1px dashed rgba(148, 163, 184, 0.28);
  border-radius: 18px;
  color: #7d8ba1;
  font-size: 14px;
  text-align: center;
}

.empty-state--detail {
  min-height: 340px;
}

.hint-text {
  color: #7d8ba1;
  font-size: 13px;
  line-height: 1.6;
}

.mt-16 {
  margin-top: 16px;
}

@media (max-width: 1280px) {
  .project-card-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .stats-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .project-card-grid,
  .stats-grid {
    grid-template-columns: 1fr;
  }

  .dataset-detail__header,
  .project-card__header,
  .project-card__footer {
    flex-direction: column;
    align-items: flex-start;
  }

  .dataset-detail__badges {
    justify-content: flex-start;
  }
}
</style>
