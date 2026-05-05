/**
 * 统一状态定义
 * 用于 StatusTag、Trial、TrainingPlan 等所有状态显示组件
 */

export const STATUS = {
  CREATED: 'created',
  QUEUED: 'queued',
  PREPARING: 'preparing',
  RUNNING: 'running',
  EXPORTING: 'exporting',
  BENCHMARKING: 'benchmarking',
  REPORTING: 'reporting',
  COMPLETED: 'completed',
  FAILED: 'failed',
  CANCELLED: 'cancelled',
  STOPPED: 'stopped',
} as const

export type StatusType = typeof STATUS[keyof typeof STATUS]

export const STATUS_LABELS: Record<StatusType, string> = {
  [STATUS.CREATED]: '已创建',
  [STATUS.QUEUED]: '等待中',
  [STATUS.PREPARING]: '准备中',
  [STATUS.RUNNING]: '运行中',
  [STATUS.EXPORTING]: '导出中',
  [STATUS.BENCHMARKING]: '基准测试中',
  [STATUS.REPORTING]: '报告中',
  [STATUS.COMPLETED]: '已完成',
  [STATUS.FAILED]: '失败',
  [STATUS.CANCELLED]: '已取消',
  [STATUS.STOPPED]: '已停止',
}

export const STATUS_COLORS: Record<StatusType, string> = {
  [STATUS.CREATED]: '#909399',
  [STATUS.QUEUED]: '#E6A23C',
  [STATUS.PREPARING]: '#409EFF',
  [STATUS.RUNNING]: '#00d4ff',
  [STATUS.EXPORTING]: '#67C23A',
  [STATUS.BENCHMARKING]: '#67C23A',
  [STATUS.REPORTING]: '#67C23A',
  [STATUS.COMPLETED]: '#67C23A',
  [STATUS.FAILED]: '#F56C6C',
  [STATUS.CANCELLED]: '#909399',
  [STATUS.STOPPED]: '#909399',
}

export const ACTIVE_STATUSES: StatusType[] = [
  STATUS.QUEUED,
  STATUS.PREPARING,
  STATUS.RUNNING,
  STATUS.EXPORTING,
  STATUS.BENCHMARKING,
  STATUS.REPORTING,
]

export const COMPLETED_STATUSES: StatusType[] = [
  STATUS.COMPLETED,
  STATUS.FAILED,
  STATUS.CANCELLED,
  STATUS.STOPPED,
]

export const isActiveStatus = (status: StatusType): boolean => {
  return ACTIVE_STATUSES.includes(status)
}

export const isCompletedStatus = (status: StatusType): boolean => {
  return COMPLETED_STATUSES.includes(status)
}
