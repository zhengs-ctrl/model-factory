<template>
  <div class="monitoring-view">
    <PageHeader title="资源监控" subtitle="实时查看宿主机、GPU、磁盘与 MinIO 吞吐">
      <template #actions>
        <div class="header-actions">
          <el-tag :type="autoRefresh ? 'success' : 'info'" effect="dark">
            {{ autoRefresh ? `实时刷新 ${refreshIntervalSec}s` : '已暂停刷新' }}
          </el-tag>
          <el-button text @click="toggleAutoRefresh">
            {{ autoRefresh ? '暂停刷新' : '恢复刷新' }}
          </el-button>
        </div>
      </template>
    </PageHeader>

    <el-alert
      :title="scopeHint"
      type="info"
      :closable="false"
      show-icon
      class="mb-16"
    />

    <div class="summary-grid">
      <div class="summary-card">
        <span class="summary-card__label">CPU</span>
        <strong class="summary-card__value">{{ cpuSummary }}</strong>
        <span class="summary-card__hint">宿主机总使用率</span>
      </div>
      <div class="summary-card">
        <span class="summary-card__label">内存</span>
        <strong class="summary-card__value">{{ memorySummary }}</strong>
        <span class="summary-card__hint">{{ memoryHint }}</span>
      </div>
      <div class="summary-card">
        <span class="summary-card__label">磁盘读取</span>
        <strong class="summary-card__value">{{ diskReadSummary }}</strong>
        <span class="summary-card__hint">宿主机实时读吞吐</span>
      </div>
      <div class="summary-card">
        <span class="summary-card__label">磁盘写入</span>
        <strong class="summary-card__value">{{ diskWriteSummary }}</strong>
        <span class="summary-card__hint">宿主机实时写吞吐</span>
      </div>
      <div class="summary-card">
        <span class="summary-card__label">MinIO 读取</span>
        <strong class="summary-card__value">{{ minioReadSummary }}</strong>
        <span class="summary-card__hint">对象存储服务输出吞吐</span>
      </div>
      <div class="summary-card">
        <span class="summary-card__label">MinIO 写入</span>
        <strong class="summary-card__value">{{ minioWriteSummary }}</strong>
        <span class="summary-card__hint">对象存储服务输入吞吐</span>
      </div>
    </div>

    <div class="chart-grid">
      <SectionPanel title="CPU 使用率" :loading="loading">
        <TimeSeriesChart :labels="labels" :series="cpuSeries" value-type="percent" :min="0" :max="100" />
      </SectionPanel>

      <SectionPanel title="内存使用率" :loading="loading">
        <TimeSeriesChart :labels="labels" :series="memorySeries" value-type="percent" :min="0" :max="100" />
      </SectionPanel>

      <SectionPanel title="磁盘读写吞吐" :loading="loading">
        <TimeSeriesChart :labels="labels" :series="diskSeries" value-type="bytes" :min="0" />
      </SectionPanel>

      <SectionPanel title="MinIO 读写吞吐" :loading="loading">
        <el-alert
          v-if="!minioReadable"
          title="MinIO 吞吐暂不可用，通常是 Docker Socket 未挂载或 MinIO 容器不可达。"
          type="warning"
          :closable="false"
          class="mb-16"
          show-icon
        />
        <TimeSeriesChart :labels="labels" :series="minioSeries" value-type="bytes" :min="0" />
      </SectionPanel>

      <SectionPanel title="GPU 利用率" :loading="loading">
        <TimeSeriesChart :labels="labels" :series="gpuUtilSeries" value-type="percent" :min="0" :max="100" />
      </SectionPanel>

      <SectionPanel title="GPU 显存占用" :loading="loading">
        <TimeSeriesChart :labels="labels" :series="gpuMemorySeries" value-type="percent" :min="0" :max="100" />
      </SectionPanel>
    </div>

    <SectionPanel title="GPU 实时状态" class="mt-16" :loading="loading">
      <div v-if="gpuCards.length > 0" class="gpu-grid">
        <div v-for="gpu in gpuCards" :key="gpu.id" class="gpu-card">
          <div class="gpu-card__head">
            <div>
              <strong>{{ gpu.name }}</strong>
              <div class="gpu-card__sub">GPU {{ gpu.id }}</div>
            </div>
            <el-tag effect="dark" type="success">{{ `${gpu.gpu_utilization ?? 0}%` }}</el-tag>
          </div>
          <div class="gpu-card__metric">
            <span>利用率</span>
            <span>{{ `${gpu.gpu_utilization ?? 0}%` }}</span>
          </div>
          <el-progress :percentage="gpu.gpu_utilization ?? 0" :stroke-width="10" />

          <div class="gpu-card__metric mt-12">
            <span>显存</span>
            <span>{{ `${gpu.memory_used_mb ?? 0} / ${gpu.memory_total_mb ?? 0} MB` }}</span>
          </div>
          <el-progress :percentage="gpu.memory_percent" :stroke-width="10" status="success" />

          <div class="gpu-card__foot">
            <span>{{ gpu.temperature_c !== null && gpu.temperature_c !== undefined ? `${gpu.temperature_c}°C` : '温度不可用' }}</span>
          </div>
        </div>
      </div>
      <el-empty v-else description="当前未检测到 GPU 指标" :image-size="80" />
    </SectionPanel>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import TimeSeriesChart from '@/components/common/TimeSeriesChart.vue'
import { formatBytes, formatDateTime } from '@/utils/format'

interface MonitoringGpu {
  id: number
  name: string
  gpu_utilization?: number
  memory_used_mb?: number
  memory_total_mb?: number
  temperature_c?: number | null
}

interface MonitoringSnapshot {
  timestamp: string
  scope: string
  cpu: { percent: number }
  memory: {
    total_bytes: number
    used_bytes: number
    available_bytes: number
    percent: number
  }
  disk: {
    read_bytes_per_sec: number
    write_bytes_per_sec: number
  }
  minio: {
    available: boolean
    container_name: string
    read_bytes_per_sec: number
    write_bytes_per_sec: number
  }
  gpus: MonitoringGpu[]
}

const REFRESH_INTERVAL_MS = 2000
const HISTORY_WINDOW_MS = 5 * 60 * 1000

const loading = ref(false)
const autoRefresh = ref(true)
const history = ref<MonitoringSnapshot[]>([])

let refreshTimer: number | null = null

const refreshIntervalSec = Math.floor(REFRESH_INTERVAL_MS / 1000)
const lastSnapshot = computed(() => history.value[history.value.length - 1] || null)
const minioReadable = computed(() => Boolean(lastSnapshot.value?.minio.available))
const cpuSummary = computed(() => `${(lastSnapshot.value?.cpu.percent ?? 0).toFixed(1)}%`)
const memorySummary = computed(() => `${(lastSnapshot.value?.memory.percent ?? 0).toFixed(1)}%`)
const memoryHint = computed(() =>
  `${formatBytes(lastSnapshot.value?.memory.used_bytes)} / ${formatBytes(lastSnapshot.value?.memory.total_bytes)}`,
)
const diskReadSummary = computed(() => formatRate(lastSnapshot.value?.disk.read_bytes_per_sec))
const diskWriteSummary = computed(() => formatRate(lastSnapshot.value?.disk.write_bytes_per_sec))
const minioReadSummary = computed(() =>
  minioReadable.value ? formatRate(lastSnapshot.value?.minio.read_bytes_per_sec) : '不可用',
)
const minioWriteSummary = computed(() =>
  minioReadable.value ? formatRate(lastSnapshot.value?.minio.write_bytes_per_sec) : '不可用',
)
const scopeHint = computed(() => {
  if (!lastSnapshot.value) return '准备采集资源指标...'
  return lastSnapshot.value.scope === 'host'
    ? `当前显示宿主机真实资源视角，最近更新时间 ${formatDateTime(lastSnapshot.value.timestamp)}`
    : `当前回退为容器视角，说明宿主机 /proc 挂载尚未生效，最近更新时间 ${formatDateTime(lastSnapshot.value.timestamp)}`
})
const labels = computed(() =>
  history.value.map((snapshot) => new Date(snapshot.timestamp).toLocaleTimeString('zh-CN', { hour12: false })),
)

const formatRate = (bytesPerSec?: number | null) => `${formatBytes(bytesPerSec || 0)}/s`
const uniqueGpuIds = computed(() => {
  const ids = new Set<number>()
  history.value.forEach((snapshot) => {
    snapshot.gpus.forEach((gpu) => ids.add(gpu.id))
  })
  return Array.from(ids).sort((a, b) => a - b)
})

const cpuSeries = computed(() => [{
  name: 'CPU',
  data: history.value.map((snapshot) => snapshot.cpu.percent),
  color: '#0f766e',
  area: true,
}])

const memorySeries = computed(() => [{
  name: '内存',
  data: history.value.map((snapshot) => snapshot.memory.percent),
  color: '#2563eb',
  area: true,
}])

const diskSeries = computed(() => [
  {
    name: '读取',
    data: history.value.map((snapshot) => snapshot.disk.read_bytes_per_sec),
    color: '#059669',
  },
  {
    name: '写入',
    data: history.value.map((snapshot) => snapshot.disk.write_bytes_per_sec),
    color: '#dc2626',
  },
])

const minioSeries = computed(() => [
  {
    name: '读取',
    data: history.value.map((snapshot) => snapshot.minio.available ? snapshot.minio.read_bytes_per_sec : null),
    color: '#7c3aed',
  },
  {
    name: '写入',
    data: history.value.map((snapshot) => snapshot.minio.available ? snapshot.minio.write_bytes_per_sec : null),
    color: '#ea580c',
  },
])

const gpuUtilSeries = computed(() =>
  uniqueGpuIds.value.map((gpuId, index) => ({
    name: `GPU ${gpuId}`,
    data: history.value.map((snapshot) => snapshot.gpus.find((gpu) => gpu.id === gpuId)?.gpu_utilization ?? null),
    color: ['#0ea5e9', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6'][index % 5],
  })),
)

const gpuMemorySeries = computed(() =>
  uniqueGpuIds.value.map((gpuId, index) => ({
    name: `GPU ${gpuId}`,
    data: history.value.map((snapshot) => {
      const gpu = snapshot.gpus.find((item) => item.id === gpuId)
      if (!gpu?.memory_total_mb) return null
      return (gpu.memory_used_mb || 0) / gpu.memory_total_mb * 100
    }),
    color: ['#06b6d4', '#84cc16', '#f97316', '#ec4899', '#6366f1'][index % 5],
  })),
)

const gpuCards = computed(() =>
  (lastSnapshot.value?.gpus || []).map((gpu) => ({
    ...gpu,
    memory_percent: gpu.memory_total_mb ? Math.round(((gpu.memory_used_mb || 0) / gpu.memory_total_mb) * 100) : 0,
  })),
)

const pushSnapshot = (snapshot: MonitoringSnapshot) => {
  const cutoff = Date.now() - HISTORY_WINDOW_MS
  history.value = [...history.value, snapshot].filter((item) => new Date(item.timestamp).getTime() >= cutoff)
}

const fetchSnapshot = async () => {
  const response = await api.system.getMonitoringSnapshot()
  pushSnapshot(response.data)
}

const refreshLiveData = async () => {
  if (!autoRefresh.value) return
  await fetchSnapshot()
}

const startRefreshLoop = () => {
  if (refreshTimer !== null) {
    window.clearInterval(refreshTimer)
  }
  refreshTimer = window.setInterval(() => {
    refreshLiveData().catch(() => undefined)
  }, REFRESH_INTERVAL_MS)
}

const stopRefreshLoop = () => {
  if (refreshTimer !== null) {
    window.clearInterval(refreshTimer)
    refreshTimer = null
  }
}

const toggleAutoRefresh = () => {
  autoRefresh.value = !autoRefresh.value
  if (autoRefresh.value) {
    startRefreshLoop()
    refreshLiveData().catch(() => undefined)
  } else {
    stopRefreshLoop()
  }
}

onMounted(async () => {
  loading.value = true
  try {
    await fetchSnapshot()
    startRefreshLoop()
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  stopRefreshLoop()
})
</script>

<style scoped>
.monitoring-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.header-actions {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.mb-16 {
  margin-bottom: 16px;
}

.mt-16 {
  margin-top: 16px;
}

.mt-12 {
  margin-top: 12px;
}

.summary-grid,
.gpu-grid,
.chart-grid {
  display: grid;
  gap: 16px;
}

.summary-grid {
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
}

.chart-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.gpu-grid {
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
}

.summary-card,
.gpu-card {
  border-radius: 16px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  overflow: hidden;
}

.summary-card {
  padding: 18px;
  color: #f8fafc;
  background:
    radial-gradient(circle at top right, rgba(45, 212, 191, 0.28), transparent 40%),
    linear-gradient(135deg, #0f172a 0%, #111827 52%, #0b1220 100%);
  box-shadow: 0 20px 48px rgba(15, 23, 42, 0.18);
}

.summary-card__label {
  display: block;
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(226, 232, 240, 0.72);
}

.summary-card__value {
  display: block;
  margin-top: 10px;
  font-size: 28px;
  line-height: 1;
}

.summary-card__hint {
  display: block;
  margin-top: 8px;
  color: rgba(226, 232, 240, 0.78);
  font-size: 13px;
}

.gpu-card {
  padding: 18px;
  background:
    linear-gradient(155deg, rgba(15, 118, 110, 0.08), rgba(255, 255, 255, 0.95)),
    #ffffff;
}

.gpu-card__head,
.gpu-card__metric,
.gpu-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.gpu-card__head {
  margin-bottom: 12px;
}

.gpu-card__sub,
.gpu-card__foot {
  font-size: 12px;
  color: #64748b;
}

.gpu-card__metric {
  font-size: 13px;
  color: #334155;
  margin-bottom: 8px;
}

@media (max-width: 1080px) {
  .chart-grid {
    grid-template-columns: 1fr;
  }
}
</style>
