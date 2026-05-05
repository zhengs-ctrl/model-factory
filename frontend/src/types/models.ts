// 项目
export interface Project {
  id: number
  name: string
  description: string
  taskType: TaskType
  categories: string[]
  status: ProjectStatus
  datasetCount: number
  experimentCount: number
  modelCount: number
  bestMap50: number | null
  createdAt: string
  updatedAt: string
}

export type TaskType = 'Detection' | 'Segmentation' | 'Classification' | 'Pose' | 'OBB'
export type ProjectStatus = 'active' | 'archived'

// 数据集
export interface Dataset {
  id: number
  projectId: number
  name: string
  currentVersion: string
  totalImages: number
  trainImages: number
  valImages: number
  totalAnnotations: number
  status: DatasetStatus
  qualityScore: number | null
  classCount: number
  createdAt: string
}

export type DatasetStatus = 'uploading' | 'valid' | 'invalid' | 'qc_running'

export interface DatasetVersion {
  id: number
  datasetId: number
  version: string
  status: 'valid' | 'invalid'
  totalImages: number
  sizeBytes: number
  qualityScore: number
  qualityReport: QualityReport | null
  createdAt: string
}

export interface QualityReport {
  totalImages: number
  totalAnnotations: number
  missingAnnotations: number
  emptyImages: number
  invalidLabels: number
  classDistribution: Record<string, number>
  sizeDistribution: { minW: number; maxW: number; avgW: number; minH: number; maxH: number; avgH: number }
  issues: QualityIssue[]
}

export interface QualityIssue {
  severity: 'error' | 'warning'
  type: string
  message: string
  count: number
}

// 基础模型
export interface BaseModel {
  id: number
  name: string
  displayName: string
  architecture: string
  sizeParams: string
  pretrained: string
  taskTypes: TaskType[]
  status: 'available' | 'disabled'
  description: string
}

// 训练计划
export interface TrainingPlan {
  id: number
  projectId: number
  name: string
  datasetVersionId: number
  baseModelId: number
  status: PlanStatus
  strategy: TrainingStrategy
  config: TrainingConfig
  trials: Trial[]
  createdAt: string
}

export type PlanStatus = 'draft' | 'running' | 'completed' | 'failed' | 'paused'
export type TrainingStrategy = 'single' | 'grid_search' | 'manual'

export interface TrainingConfig {
  epochs: number
  imgsz: number
  batch: number
  lr0: number
  optimizer: string
  mosaic: number
  mixup: number
  augment: boolean
  patience: number
  seed: number
}

// Trial（一次训练实验）
export interface Trial {
  id: number
  planId: number
  expNo: string
  status: TrialStatus
  config: TrainingConfig
  metrics: TrialMetrics | null
  gpuId: number | null
  startedAt: string | null
  finishedAt: string | null
  duration: number | null
  logPath: string | null
}

export type TrialStatus = 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface TrialMetrics {
  map50: number
  map50_95: number
  precision: number
  recall: number
  f1: number
  perClassAp: Record<string, number>
  lossCurve: number[]
  mapCurve: number[]
}

// 模型
export interface Model {
  id: number
  projectId: number
  experimentId: number
  version: string
  baseModel: string
  status: ModelStatus
  map50: number
  map50_95: number
  exportFormats: string[]
  sizeBytes: number
  tags: string[]
  createdAt: string
}

export type ModelStatus = 'testing' | 'verified' | 'deployed' | 'deprecated'

export interface ModelExport {
  id: number
  modelId: number
  format: 'onnx' | 'tensorrt' | 'ncnn' | 'openvino'
  status: 'pending' | 'completed' | 'failed'
  filePath: string
  sizeBytes: number
  createdAt: string
}

// 发布
export interface Release {
  id: number
  projectId: number
  modelId: number
  modelVersion: string
  status: ReleaseStatus
  notes: string
  requester: string
  reviewer: string | null
  reviewedAt: string | null
  createdAt: string
}

export type ReleaseStatus = 'pending' | 'approved' | 'rejected'

// GPU
export interface GpuStatus {
  id: number
  name: string
  utilization: number
  memoryUsed: number
  memoryTotal: number
  temperature: number
  runningJobId: number | null
}

// 用户
export interface User {
  id: number
  username: string
  email: string
  role: string
  avatar: string | null
}

// 训练报告
export interface TrainingReport {
  id: number
  experimentId: number
  htmlPath: string
  pdfPath: string | null
  status: 'pending' | 'completed' | 'failed'
  createdAt: string
}
