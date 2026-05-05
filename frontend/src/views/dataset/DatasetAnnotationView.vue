<template>
  <div class="annotation-view">
    <PageHeader
      eyebrow="Dataset Annotation"
      title="标注可视化"
      :subtitle="pageSubtitle"
      description="按数据集版本浏览图片，并叠加显示 YOLO 标注框。当前页面为只读预览，不修改标注文件。"
    >
      <template #actions>
        <el-button @click="backToDataset">返回数据集详情</el-button>
        <el-button type="primary" :disabled="!selectedSample" @click="reloadImage">刷新图片</el-button>
      </template>
    </PageHeader>

    <SectionPanel title="数据上下文" :loading="loadingContext">
      <div class="context-grid">
        <el-select :model-value="selectedProjectId" placeholder="选择项目" @change="handleProjectChange">
          <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
        </el-select>
        <el-select :model-value="selectedDatasetId" placeholder="选择数据集" :disabled="!datasets.length" @change="handleDatasetChange">
          <el-option v-for="dataset in datasets" :key="dataset.id" :label="dataset.name" :value="dataset.id" />
        </el-select>
        <el-select :model-value="selectedVersionId" placeholder="选择版本" :disabled="!versions.length" @change="handleVersionChange">
          <el-option v-for="version in versions" :key="version.id" :label="formatVersionLabel(version)" :value="version.id" />
        </el-select>
        <el-select v-model="filters.split" placeholder="Split" @change="handleFilterChange">
          <el-option v-for="split in splits" :key="split" :label="split" :value="split" />
        </el-select>
        <el-select v-model="filters.class_id" clearable placeholder="类别" @change="handleFilterChange">
          <el-option v-for="item in classes" :key="item.id" :label="`${item.name} (${item.count})`" :value="item.id" />
        </el-select>
        <el-select v-model="filters.annotation_state" placeholder="标注状态" @change="handleFilterChange">
          <el-option label="全部图片" value="all" />
          <el-option label="有标注" value="annotated" />
          <el-option label="无标注" value="empty" />
        </el-select>
      </div>
    </SectionPanel>

    <div class="annotation-layout">
      <SectionPanel title="图片预览" class="preview-panel">
        <template #headerExtra>
          <div class="preview-actions">
            <el-switch v-model="showBoxes" active-text="显示标注" />
            <el-switch v-model="showLabels" active-text="显示类别" />
            <el-button size="small" @click="zoomOut">缩小</el-button>
            <el-button size="small" @click="resetZoom">{{ zoomPercent }}</el-button>
            <el-button size="small" @click="resetZoom">原始大小</el-button>
            <el-button size="small" @click="zoomIn">放大</el-button>
          </div>
        </template>

        <div v-if="selectedSample" class="preview-stage">
          <div
            ref="canvasRef"
            :class="['preview-canvas', { 'preview-canvas--draggable': zoomLevel > 1, 'preview-canvas--dragging': isDragging }]"
            @wheel.prevent="handleCanvasWheel"
            @pointerdown="startDrag"
            @pointermove="handleDrag"
            @pointerup="stopDrag"
            @pointercancel="stopDrag"
            @lostpointercapture="stopDrag"
          >
            <button
              class="preview-nav preview-nav--prev"
              type="button"
              :disabled="!canGoPrevious || loadingImage"
              aria-label="上一张图片"
              @click.stop="goPreviousSample"
            >
              <el-icon><ArrowLeft /></el-icon>
            </button>
            <div ref="imageFrameRef" class="image-frame" :style="imageFrameStyle">
              <img
                v-if="imageUrl"
                ref="imageRef"
                class="preview-image"
                :src="imageUrl"
                :alt="selectedSample.file_name"
                draggable="false"
                @dragstart.prevent
                @load="updateImageBox"
              />
              <div
                v-if="showBoxes && selectedSample.image_id === loadedImageId && imageBox.width && imageBox.height"
                class="box-layer"
              >
                <div
                  v-for="(box, index) in selectedSample.annotations"
                  :key="`${selectedSample.image_id}-${index}`"
                  class="annotation-box"
                  :style="boxStyle(box)"
                >
                  <span v-if="showLabels" class="annotation-label">{{ box.class_name }}</span>
                </div>
              </div>
            </div>
            <button
              class="preview-nav preview-nav--next"
              type="button"
              :disabled="!canGoNext || loadingImage"
              aria-label="下一张图片"
              @click.stop="goNextSample"
            >
              <el-icon><ArrowRight /></el-icon>
            </button>
            <div v-if="loadingImage" class="preview-loading">
              <span class="loading-spinner"></span>
              <span>加载图片中...</span>
            </div>
          </div>
          <div class="preview-meta">
            <strong>{{ selectedSample.file_name }}</strong>
            <span>{{ selectedSample.relative_path }}</span>
            <el-tag :type="selectedSample.has_annotations ? 'success' : 'info'" effect="plain">
              {{ selectedSample.annotations.length }} 个标注
            </el-tag>
          </div>
        </div>
        <div v-else class="empty-state empty-state--preview">当前筛选条件下没有图片。</div>

        <div class="filmstrip-panel">
          <div class="filmstrip-panel__header">
            <span>样本缩略图</span>
            <span class="hint-text">{{ samplesTotal }} 张</span>
          </div>
          <div v-if="samples.length" class="sample-grid">
            <button
              v-for="sample in samples"
              :key="sample.image_id"
              :class="['sample-card', selectedSample?.image_id === sample.image_id ? 'sample-card--active' : '']"
              type="button"
              @click="selectSample(sample)"
            >
              <div
                :class="[
                  'sample-card__thumb',
                  loadedThumbnailIds.has(sample.image_id) ? 'sample-card__thumb--loaded' : '',
                  failedThumbnailIds.has(sample.image_id) ? 'sample-card__thumb--failed' : '',
                ]"
              >
                <img
                  v-if="sample.thumbnail_url && !failedThumbnailIds.has(sample.image_id)"
                  :src="sample.thumbnail_url"
                  :alt="sample.file_name"
                  loading="lazy"
                  draggable="false"
                  @load="markThumbnailLoaded(sample.image_id)"
                  @error="markThumbnailFailed(sample.image_id)"
                />
                <div
                  v-if="
                    sample.thumbnail_url &&
                    !loadedThumbnailIds.has(sample.image_id) &&
                    !failedThumbnailIds.has(sample.image_id)
                  "
                  class="thumb-loading"
                >
                  <span class="loading-spinner loading-spinner--small"></span>
                  <span>加载中</span>
                </div>
                <span v-if="!sample.thumbnail_url || failedThumbnailIds.has(sample.image_id)" class="thumb-fallback">
                  {{ failedThumbnailIds.has(sample.image_id) ? '无图' : sample.file_name.slice(0, 2).toUpperCase() }}
                </span>
              </div>
              <div class="sample-card__name" :title="sample.file_name">{{ sample.file_name }}</div>
              <div class="sample-card__meta">
                <span>{{ sample.annotations.length }} 标注</span>
                <span>{{ sample.split }}</span>
              </div>
            </button>
          </div>
          <div v-else class="empty-state">当前筛选条件下没有图片。</div>
          <el-pagination
            v-if="samplesTotal > filters.page_size"
            class="pager"
            layout="prev, pager, next"
            :current-page="filters.page"
            :page-size="filters.page_size"
            :total="samplesTotal"
            @current-change="handlePageChange"
          />
        </div>
      </SectionPanel>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import { buildProjectDatasetCenterLocation } from '@/utils/projectRoutes'

type DatasetItem = {
  id: number
  name: string
  current_version: string
  versions: VersionItem[]
}

type VersionItem = {
  id: number
  version: string
  status: string
}

type ClassItem = {
  id: number
  name: string
  count: number
}

type AnnotationBox = {
  class_id: number
  class_name: string
  x_center: number
  y_center: number
  width: number
  height: number
}

type SampleItem = {
  image_id: string
  file_name: string
  relative_path: string
  thumbnail_url: string
  split: string
  has_annotations: boolean
  annotations: AnnotationBox[]
}

const route = useRoute()
const router = useRouter()
const projects = ref<any[]>([])
const datasets = ref<DatasetItem[]>([])
const versions = ref<VersionItem[]>([])
const classes = ref<ClassItem[]>([])
const splits = ref<string[]>(['val'])
const samples = ref<SampleItem[]>([])
const loadedThumbnailIds = reactive(new Set<string>())
const failedThumbnailIds = reactive(new Set<string>())
const selectedProjectId = ref<number | null>(null)
const selectedDatasetId = ref<number | null>(null)
const selectedVersionId = ref<number | null>(null)
const selectedSample = ref<SampleItem | null>(null)
const samplesTotal = ref(0)
const loadingContext = ref(false)
const loadingSamples = ref(false)
const loadingImage = ref(false)
const imageUrl = ref('')
const loadedImageId = ref('')
const selectedSampleIndex = ref(-1)
const canvasRef = ref<HTMLDivElement | null>(null)
const imageRef = ref<HTMLImageElement | null>(null)
const imageFrameRef = ref<HTMLDivElement | null>(null)
const imageBox = reactive({ width: 0, height: 0 })
const showBoxes = ref(true)
const showLabels = ref(true)
const zoomLevel = ref(1)
const panX = ref(0)
const panY = ref(0)
const isDragging = ref(false)
const MIN_ZOOM = 0.25
const MAX_ZOOM = 5
const ZOOM_STEP = 0.15
let dragPointerId: number | null = null
let dragStartX = 0
let dragStartY = 0
let dragOriginX = 0
let dragOriginY = 0
let pendingPanX = 0
let pendingPanY = 0
let dragFrameId = 0
let imageRequestId = 0
const filters = reactive({
  split: 'val',
  class_id: undefined as number | undefined,
  annotation_state: 'all',
  page: 1,
  page_size: 60,
})

const parseNumber = (value: unknown) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null
}

const pageSubtitle = computed(() => {
  const dataset = datasets.value.find((item) => item.id === selectedDatasetId.value)
  const version = versions.value.find((item) => item.id === selectedVersionId.value)
  return dataset && version ? `${dataset.name} / ${version.version}` : '选择数据集版本后查看图片与标注框'
})

const zoomPercent = computed(() => `${Math.round(zoomLevel.value * 100)}%`)
const canGoPrevious = computed(() => filters.page > 1 || selectedSampleIndex.value > 0)
const canGoNext = computed(() => {
  if (selectedSampleIndex.value < 0) return false
  return selectedSampleIndex.value < samples.value.length - 1 || filters.page * filters.page_size < samplesTotal.value
})

const imageFrameStyle = computed(() => ({
  transform: `translate(${panX.value}px, ${panY.value}px) scale(${zoomLevel.value})`,
}))

const formatVersionLabel = (version: VersionItem) => {
  const dataset = datasets.value.find((item) => item.id === selectedDatasetId.value)
  const current = dataset?.current_version === version.version ? ' · 当前' : ''
  return `${version.version}${current} · ${version.status}`
}

const syncRoute = () => {
  if (!selectedProjectId.value || !selectedDatasetId.value || !selectedVersionId.value) return
  const nextQuery = {
    project_id: String(selectedProjectId.value),
    dataset_id: String(selectedDatasetId.value),
    version_id: String(selectedVersionId.value),
    split: filters.split,
  }
  const currentQuery = route.query
  if (
    currentQuery.project_id === nextQuery.project_id &&
    currentQuery.dataset_id === nextQuery.dataset_id &&
    currentQuery.version_id === nextQuery.version_id &&
    String(currentQuery.split || 'val') === nextQuery.split
  ) {
    return
  }
  router.replace({
    path: '/datasets/annotations',
    query: nextQuery,
  })
}

const loadContext = async (preferredProjectId?: number | null) => {
  loadingContext.value = true
  try {
    const projectsRes = await api.project.getList({ page_size: 100 })
    projects.value = projectsRes.data.items || []
    selectedProjectId.value = preferredProjectId || parseNumber(route.query.project_id) || projects.value[0]?.id || null
    if (!selectedProjectId.value) return

    const detailRes = await api.dataset.getProjectDetail(selectedProjectId.value)
    datasets.value = detailRes.data.datasets || []
    selectedDatasetId.value = parseNumber(route.query.dataset_id) || datasets.value[0]?.id || null
    const selectedDataset = datasets.value.find((item) => item.id === selectedDatasetId.value) || datasets.value[0]
    if (!selectedDataset) return
    selectedDatasetId.value = selectedDataset.id
    versions.value = selectedDataset.versions || []
    selectedVersionId.value = parseNumber(route.query.version_id) || versions.value[0]?.id || null
    filters.split = String(route.query.split || 'val')
  } finally {
    loadingContext.value = false
  }
}

const resetThumbnailStates = () => {
  loadedThumbnailIds.clear()
  failedThumbnailIds.clear()
}

const markThumbnailLoaded = (imageId: string) => {
  failedThumbnailIds.delete(imageId)
  loadedThumbnailIds.add(imageId)
}

const markThumbnailFailed = (imageId: string) => {
  loadedThumbnailIds.delete(imageId)
  failedThumbnailIds.add(imageId)
}

const loadSamples = async (preferredEdge: 'first' | 'last' = 'first') => {
  if (!selectedDatasetId.value || !selectedVersionId.value) return
  loadingSamples.value = true
  try {
    const response = await api.dataset.getAnnotationSamples(selectedDatasetId.value, selectedVersionId.value, {
      split: filters.split,
      page: filters.page,
      page_size: filters.page_size,
      class_id: filters.class_id,
      annotation_state: filters.annotation_state,
    })
    samples.value = response.data.samples || []
    resetThumbnailStates()
    samplesTotal.value = response.data.total || 0
    classes.value = response.data.classes || []
    splits.value = response.data.splits?.length ? response.data.splits : [filters.split]
    filters.split = response.data.split || filters.split
    selectSampleByIndex(preferredEdge === 'last' ? samples.value.length - 1 : 0)
    await loadSelectedImage()
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '加载标注样本失败')
  } finally {
    loadingSamples.value = false
  }
}

const releaseImageUrl = () => {
  imageRequestId += 1
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
  imageUrl.value = ''
  loadedImageId.value = ''
  imageBox.width = 0
  imageBox.height = 0
  resetZoom()
}

const loadSelectedImage = async () => {
  if (!selectedDatasetId.value || !selectedVersionId.value || !selectedSample.value) return
  const requestId = ++imageRequestId
  const previousUrl = imageUrl.value
  imageBox.width = 0
  imageBox.height = 0
  loadedImageId.value = ''
  resetZoom()
  loadingImage.value = true
  try {
    const imageId = selectedSample.value.image_id
    const response = await api.dataset.getAnnotationImage(selectedDatasetId.value, selectedVersionId.value, imageId)
    if (requestId !== imageRequestId) return
    const nextUrl = URL.createObjectURL(response.data)
    if (previousUrl) URL.revokeObjectURL(previousUrl)
    imageUrl.value = nextUrl
    loadedImageId.value = imageId
    await nextTick()
    updateImageBox()
  } finally {
    if (requestId === imageRequestId) {
      loadingImage.value = false
    }
  }
}

const reloadImage = () => {
  loadSelectedImage().catch(() => undefined)
}

const clampZoom = (value: number) => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, value))

const setZoom = (value: number) => {
  zoomLevel.value = clampZoom(value)
}

const flushPendingPan = () => {
  if (!dragFrameId) return
  cancelAnimationFrame(dragFrameId)
  dragFrameId = 0
  panX.value = pendingPanX
  panY.value = pendingPanY
}

const queuePanUpdate = (nextPanX: number, nextPanY: number) => {
  pendingPanX = nextPanX
  pendingPanY = nextPanY
  if (dragFrameId) return
  dragFrameId = requestAnimationFrame(() => {
    dragFrameId = 0
    panX.value = pendingPanX
    panY.value = pendingPanY
  })
}

const releasePointerCapture = (target?: EventTarget | null) => {
  if (!(target instanceof HTMLElement) || dragPointerId === null || !target.hasPointerCapture(dragPointerId)) return
  target.releasePointerCapture(dragPointerId)
}

const resetZoom = () => {
  releasePointerCapture(canvasRef.value)
  flushPendingPan()
  zoomLevel.value = 1
  panX.value = 0
  panY.value = 0
  isDragging.value = false
  dragPointerId = null
}

const zoomBy = (delta: number) => {
  setZoom(zoomLevel.value + delta)
}

const zoomIn = () => {
  zoomBy(ZOOM_STEP)
}

const zoomOut = () => {
  zoomBy(-ZOOM_STEP)
}

const handleCanvasWheel = (event: WheelEvent) => {
  const frame = imageFrameRef.value
  if (!frame || !imageUrl.value) return

  const currentZoom = zoomLevel.value
  const direction = event.deltaY < 0 ? 1 : -1
  const nextZoom = clampZoom(currentZoom + direction * ZOOM_STEP)
  if (nextZoom === currentZoom) return

  const frameRect = frame.getBoundingClientRect()
  const imagePointX = (event.clientX - frameRect.left) / currentZoom
  const imagePointY = (event.clientY - frameRect.top) / currentZoom
  const nextLeft = event.clientX - imagePointX * nextZoom
  const nextTop = event.clientY - imagePointY * nextZoom

  panX.value += nextLeft - frameRect.left
  panY.value += nextTop - frameRect.top
  zoomLevel.value = nextZoom
}

const startDrag = (event: PointerEvent) => {
  if (event.button !== 0 || zoomLevel.value <= 1) return
  event.preventDefault()
  flushPendingPan()
  const canvas = event.currentTarget as HTMLDivElement
  canvas.setPointerCapture(event.pointerId)
  dragPointerId = event.pointerId
  isDragging.value = true
  dragStartX = event.clientX
  dragStartY = event.clientY
  dragOriginX = panX.value
  dragOriginY = panY.value
  pendingPanX = panX.value
  pendingPanY = panY.value
}

const handleDrag = (event: PointerEvent) => {
  if (!isDragging.value || event.pointerId !== dragPointerId) return
  event.preventDefault()
  queuePanUpdate(
    dragOriginX + (event.clientX - dragStartX),
    dragOriginY + (event.clientY - dragStartY),
  )
}

const stopDrag = (event?: PointerEvent) => {
  if (event && dragPointerId !== null && event.pointerId !== dragPointerId) return
  releasePointerCapture(event?.currentTarget)
  flushPendingPan()
  isDragging.value = false
  dragPointerId = null
}

const updateImageBox = () => {
  const image = imageRef.value
  if (!image) return
  imageBox.width = image.clientWidth
  imageBox.height = image.clientHeight
}

const boxStyle = (box: AnnotationBox) => {
  const left = Math.max(0, (box.x_center - box.width / 2) * 100)
  const top = Math.max(0, (box.y_center - box.height / 2) * 100)
  const width = Math.min(100, box.width * 100)
  const height = Math.min(100, box.height * 100)
  return {
    left: `${left}%`,
    top: `${top}%`,
    width: `${width}%`,
    height: `${height}%`,
  }
}

const selectSampleByIndex = (index: number) => {
  const sample = samples.value[index] || null
  selectedSampleIndex.value = sample ? index : -1
  selectedSample.value = sample
}

const selectSample = async (sample: SampleItem) => {
  const index = samples.value.findIndex((item) => item.image_id === sample.image_id)
  selectSampleByIndex(index >= 0 ? index : 0)
  await loadSelectedImage()
}

const selectPageEdgeSample = async (page: number, edge: 'first' | 'last') => {
  filters.page = page
  await loadSamples(edge)
}

const goPreviousSample = async () => {
  if (!canGoPrevious.value || loadingImage.value) return
  if (selectedSampleIndex.value > 0) {
    selectSampleByIndex(selectedSampleIndex.value - 1)
    await loadSelectedImage()
    return
  }
  if (filters.page > 1) {
    await selectPageEdgeSample(filters.page - 1, 'last')
  }
}

const goNextSample = async () => {
  if (!canGoNext.value || loadingImage.value) return
  if (selectedSampleIndex.value < samples.value.length - 1) {
    selectSampleByIndex(selectedSampleIndex.value + 1)
    await loadSelectedImage()
    return
  }
  if (filters.page * filters.page_size < samplesTotal.value) {
    await selectPageEdgeSample(filters.page + 1, 'first')
  }
}

const handleProjectChange = async (projectId: number) => {
  selectedProjectId.value = projectId
  selectedDatasetId.value = null
  selectedVersionId.value = null
  filters.page = 1
  await loadContext(projectId)
  syncRoute()
  await loadSamples()
}

const handleDatasetChange = async (datasetId: number) => {
  selectedDatasetId.value = datasetId
  const dataset = datasets.value.find((item) => item.id === datasetId)
  versions.value = dataset?.versions || []
  selectedVersionId.value = versions.value[0]?.id || null
  filters.page = 1
  syncRoute()
  await loadSamples()
}

const handleVersionChange = async (versionId: number) => {
  selectedVersionId.value = versionId
  filters.page = 1
  syncRoute()
  await loadSamples()
}

const handleFilterChange = async () => {
  filters.page = 1
  syncRoute()
  await loadSamples()
}

const handlePageChange = async (page: number) => {
  filters.page = page
  await loadSamples()
}

const backToDataset = () => {
  if (!selectedProjectId.value) {
    router.push('/datasets')
    return
  }
  router.push(buildProjectDatasetCenterLocation(selectedProjectId.value, {
    ...(selectedDatasetId.value ? { dataset_id: selectedDatasetId.value } : {}),
    ...(selectedVersionId.value ? { version_id: selectedVersionId.value } : {}),
  }))
}

watch(() => route.fullPath, async () => {
  await loadContext()
  syncRoute()
  await loadSamples()
}, { immediate: true })

onMounted(() => {
  window.addEventListener('resize', updateImageBox)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', updateImageBox)
  releasePointerCapture(canvasRef.value)
  flushPendingPan()
  releaseImageUrl()
})
</script>

<style scoped>
.annotation-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.context-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
}

.annotation-layout {
  display: block;
}

.sample-grid {
  display: flex;
  gap: 10px;
  overflow-x: auto;
  padding: 4px 2px 10px;
  scroll-snap-type: x proximity;
}

.sample-card {
  flex: 0 0 136px;
  padding: 8px;
  border: 1px solid rgba(15, 23, 42, 0.1);
  border-radius: 8px;
  background: rgba(248, 250, 252, 0.94);
  cursor: pointer;
  text-align: left;
  scroll-snap-align: start;
  transition: border-color 160ms ease, box-shadow 160ms ease, transform 160ms ease;
}

.sample-card:hover,
.sample-card:focus-visible {
  border-color: rgba(21, 94, 239, 0.34);
  box-shadow: 0 10px 24px rgba(15, 23, 42, 0.12);
  transform: translateY(-1px);
}

.sample-card--active {
  border-color: rgba(21, 94, 239, 0.72);
  background: #eff6ff;
  box-shadow: 0 0 0 2px rgba(21, 94, 239, 0.12);
}

.sample-card__thumb {
  position: relative;
  isolation: isolate;
  display: grid;
  width: 100%;
  aspect-ratio: 4 / 3;
  place-items: center;
  overflow: hidden;
  border-radius: 6px;
  background: #0b1220;
  color: #cbd5e1;
  font-size: 16px;
  font-weight: 800;
}

.sample-card__thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  opacity: 0;
  transition: opacity 180ms ease;
}

.sample-card__thumb--loaded img {
  opacity: 1;
}

.thumb-loading {
  position: absolute;
  inset: 0;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  background:
    radial-gradient(circle at 50% 45%, rgba(30, 41, 59, 0.72), rgba(2, 6, 23, 0.9)),
    #0b1220;
  color: #e2e8f0;
  font-size: 12px;
  font-weight: 700;
}

.thumb-fallback {
  position: absolute;
  inset: 0;
  z-index: 1;
  display: grid;
  place-items: center;
  letter-spacing: 0.04em;
}

.sample-card__name {
  overflow: hidden;
  margin-top: 8px;
  color: #10233f;
  font-size: 12px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sample-card__meta,
.preview-actions,
.preview-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.sample-card__meta {
  justify-content: space-between;
  margin-top: 6px;
  color: #7d8ba1;
  font-size: 11px;
}

.preview-stage {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.preview-canvas {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: min(62vh, 680px);
  max-width: 100%;
  overflow: hidden;
  padding: 16px;
  border-radius: 18px;
  background: #0b1220;
  user-select: none;
  touch-action: none;
  -webkit-user-select: none;
}

.preview-canvas:hover .preview-nav,
.preview-canvas:focus-within .preview-nav {
  opacity: 1;
  transform: translateY(-50%) translateX(0);
  pointer-events: auto;
}

.preview-canvas--draggable {
  cursor: grab;
}

.preview-canvas--dragging {
  cursor: grabbing;
}

.preview-canvas--dragging .image-frame {
  transition: none;
}

.preview-nav {
  position: absolute;
  top: 50%;
  z-index: 3;
  display: grid;
  width: 46px;
  height: 62px;
  place-items: center;
  border: 1px solid rgba(226, 232, 240, 0.48);
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.68);
  color: #f8fafc;
  cursor: pointer;
  opacity: 0;
  pointer-events: none;
  transform: translateY(-50%);
  transition: opacity 160ms ease, transform 160ms ease, background 160ms ease;
}

.preview-nav:hover,
.preview-nav:focus-visible {
  background: rgba(15, 23, 42, 0.86);
}

.preview-nav:disabled {
  cursor: not-allowed;
  opacity: 0.32;
}

.preview-nav--prev {
  left: 18px;
  transform: translateY(-50%) translateX(-8px);
}

.preview-nav--next {
  right: 18px;
  transform: translateY(-50%) translateX(8px);
}

.preview-loading {
  position: absolute;
  left: 50%;
  top: 50%;
  z-index: 4;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 7px 12px;
  border: 1px solid rgba(226, 232, 240, 0.26);
  border-radius: 999px;
  background: rgba(15, 23, 42, 0.76);
  color: #e2e8f0;
  font-size: 12px;
  transform: translate(-50%, -50%);
}

.loading-spinner {
  width: 16px;
  height: 16px;
  border: 2px solid rgba(226, 232, 240, 0.55);
  border-top-color: transparent;
  border-radius: 999px;
  animation: spin 760ms linear infinite;
}

.loading-spinner--small {
  width: 13px;
  height: 13px;
  border-width: 2px;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

@media (prefers-reduced-motion: reduce) {
  .sample-card__thumb img {
    transition: none;
  }

  .loading-spinner {
    animation: none;
  }
}

.image-frame {
  position: relative;
  display: inline-block;
  max-width: 100%;
  line-height: 0;
  transform-origin: 0 0;
  transition: transform 120ms ease-out;
  will-change: transform;
}

.preview-image {
  display: block;
  width: auto;
  height: auto;
  max-width: 100%;
  max-height: min(62vh, 640px);
  object-fit: contain;
  pointer-events: none;
  user-select: none;
  -webkit-user-drag: none;
  -webkit-user-select: none;
}

.box-layer {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.annotation-box {
  position: absolute;
  border: 2px solid #22c55e;
  box-shadow: 0 0 0 1px rgba(15, 23, 42, 0.45);
}

.annotation-label {
  position: absolute;
  left: -2px;
  top: -22px;
  padding: 2px 6px;
  border-radius: 6px 6px 6px 0;
  background: #22c55e;
  color: #052e16;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.preview-meta {
  color: #64748b;
}

.preview-meta strong {
  color: #10233f;
}

.filmstrip-panel {
  margin-top: 18px;
  padding: 12px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 8px;
  background: linear-gradient(180deg, rgba(248, 250, 252, 0.92), rgba(241, 245, 249, 0.78));
}

.filmstrip-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
  color: #10233f;
  font-size: 13px;
  font-weight: 700;
}

.empty-state {
  display: grid;
  min-height: 180px;
  place-items: center;
  border: 1px dashed rgba(148, 163, 184, 0.32);
  border-radius: 16px;
  color: #64748b;
}

.empty-state--preview {
  min-height: 420px;
}

.hint-text {
  color: #64748b;
  font-size: 13px;
}

.pager {
  margin-top: 14px;
  justify-content: center;
}

@media (max-width: 1200px) {
  .context-grid {
    grid-template-columns: 1fr;
  }

  .preview-nav {
    opacity: 1;
    pointer-events: auto;
  }
}

@media (max-width: 760px) {
  .preview-canvas {
    min-height: 360px;
    padding: 10px;
  }

  .preview-nav {
    width: 40px;
    height: 54px;
  }

  .preview-nav--prev {
    left: 10px;
  }

  .preview-nav--next {
    right: 10px;
  }

  .sample-card {
    flex-basis: 118px;
  }
}
</style>
