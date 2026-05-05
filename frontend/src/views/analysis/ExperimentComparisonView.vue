<template>
  <div class="experiment-comparison-view">
    <PageHeader title="实验对比" subtitle="在项目、任务、Trial 维度比较训练结果、参数和训练元信息" />

    <WorkflowContextPanel
      eyebrow="Comparison"
      title="对比页跟随当前项目 / 任务上下文"
      description="当前页面用于比较任务内多个 Trial，或比较项目内多个任务的代表结果。完成对比后可继续查看报告、模型评分或一键优化训练。"
      :items="comparisonContextItems"
    >
      <el-button :disabled="!projectId || !taskId" @click="openTraining">返回训练管理</el-button>
      <el-button :disabled="!projectId || !taskId" @click="openTrainingReport">训练报告</el-button>
      <el-button :disabled="!projectId" @click="openModelScoring">模型评分</el-button>
    </WorkflowContextPanel>

    <SectionPanel title="对比范围">
      <div class="toolbar-grid">
        <el-form-item label="项目" class="toolbar-item">
          <el-select
            v-model="projectId"
            placeholder="选择项目"
            filterable
            style="width: 100%"
            @change="handleProjectChange"
          >
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="对比模式" class="toolbar-item">
          <el-segmented v-model="mode" :options="modeOptions" block @change="handleModeChange" />
        </el-form-item>
        <el-form-item v-if="mode === 'task_trials'" label="训练任务" class="toolbar-item">
          <el-select
            v-model="taskId"
            placeholder="选择训练任务"
            filterable
            style="width: 100%"
            :disabled="trainingTasks.length === 0"
            @change="handleTaskChange"
          >
            <el-option v-for="task in trainingTasks" :key="task.id" :label="task.name" :value="task.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-else label="任务代表 Trial" class="toolbar-item">
          <el-select v-model="selectionMode" style="width: 100%" @change="handleProjectTaskModeChange">
            <el-option label="最佳 completed Trial" value="best_trial" />
            <el-option label="最近一次 completed Trial" value="latest_completed" />
          </el-select>
        </el-form-item>
      </div>

      <div class="toolbar-hint">
        <el-tag effect="plain">最多可同时对比 5 项</el-tag>
        <el-tag effect="plain" type="info">默认只展示 completed 结果</el-tag>
      </div>
    </SectionPanel>

    <SectionPanel title="候选项" class="mt-16" :loading="candidatesLoading">
      <div class="candidate-toolbar">
        <div class="hint-text">
          {{ mode === 'task_trials' ? '请选择同一任务下的 Trial 进行对比。' : '请选择同一项目下的训练任务进行对比。' }}
        </div>
        <div class="candidate-toolbar__actions">
          <el-button :disabled="selectedKeys.length === 0" @click="clearSelection">清空选择</el-button>
          <el-button type="primary" :disabled="selectedKeys.length === 0" :loading="comparisonLoading" @click="runComparison">
            开始对比
          </el-button>
        </div>
      </div>

      <el-table :data="candidateRows" row-key="selection_key" empty-text="当前范围内暂无可对比数据">
        <el-table-column label="" width="72">
          <template #default="{ row }">
            <el-checkbox
              :model-value="selectedKeys.includes(row.selection_key)"
              :disabled="isSelectionDisabled(row)"
              @change="toggleSelection(row)"
            />
          </template>
        </el-table-column>
        <el-table-column v-if="mode === 'task_trials'" prop="plan_name" label="训练计划" min-width="180" show-overflow-tooltip />
        <el-table-column v-else prop="task_name" label="训练任务" min-width="180" show-overflow-tooltip />
        <el-table-column v-if="mode === 'task_trials'" prop="exp_no" label="Trial" min-width="110" />
        <el-table-column v-else prop="plan_name" label="代表计划" min-width="180" show-overflow-tooltip />
        <el-table-column v-if="mode === 'project_tasks'" prop="exp_no" label="代表 Trial" min-width="110" />
        <el-table-column prop="base_model_name" label="基础模型" min-width="150" show-overflow-tooltip />
        <el-table-column prop="dataset_version_label" label="数据集版本" min-width="180" show-overflow-tooltip />
        <el-table-column label="训练类型" width="110">
          <template #default="{ row }">{{ trainingModeLabel(row.training_mode) }}</template>
        </el-table-column>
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
        <el-table-column label="完成时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.finished_at) }}</template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <SectionPanel title="对比结果" class="mt-16" :loading="comparisonLoading">
      <el-empty v-if="selectedKeys.length === 0" description="请选择至少一项后开始对比" />
      <el-empty v-else-if="!comparisonData" description="点击“开始对比”查看结果" />
      <template v-else>
        <div class="summary-grid">
          <div v-for="card in comparisonData.summary_cards" :key="card.key" class="summary-card">
            <span class="summary-card__label">{{ card.label }}</span>
            <strong class="summary-card__value">{{ card.value }}</strong>
          </div>
        </div>

        <div class="selected-grid mt-16">
          <div v-for="item in comparisonData.selection_rows" :key="item.selection_key" class="selected-card">
            <div class="selected-card__title">{{ comparisonLabel(item) }}</div>
            <div class="selected-card__meta">{{ item.base_model_name || '-' }} / {{ item.dataset_version_label || '-' }}</div>
            <div class="selected-card__metrics">
              <span>mAP50 {{ formatMetric(item.map50) }}</span>
              <span>Precision {{ formatMetric(item.precision) }}</span>
              <span>Recall {{ formatMetric(item.recall) }}</span>
            </div>
          </div>
        </div>

        <el-table :data="comparisonData.metric_rows" class="mt-16" empty-text="暂无指标数据">
          <el-table-column prop="label" label="指标" min-width="140" />
          <el-table-column
            v-for="item in comparisonData.selection_rows"
            :key="`metric-${item.selection_key}`"
            :label="comparisonLabel(item)"
            min-width="170"
          >
            <template #default="{ row }">
              <span :class="{ 'metric-best': row.best_key === item.selection_key }">
                {{ formatMetric(row.values?.[item.selection_key]) }}
              </span>
            </template>
          </el-table-column>
        </el-table>

        <el-table :data="basicParameterRows" class="mt-16" empty-text="暂无基础参数">
          <el-table-column prop="label" label="基础参数" min-width="140" />
          <el-table-column
            v-for="item in comparisonData.selection_rows"
            :key="`basic-${item.selection_key}`"
            :label="comparisonLabel(item)"
            min-width="170"
          >
            <template #default="{ row }">
              <span :class="{ 'metric-best': row.has_difference }">
                {{ formatParameter(row.values?.[item.selection_key]) }}
              </span>
            </template>
          </el-table-column>
        </el-table>

        <el-table :data="advancedParameterRows" class="mt-16" empty-text="当前没有高级参数差异">
          <el-table-column prop="label" label="高级参数差异" min-width="140" />
          <el-table-column
            v-for="item in comparisonData.selection_rows"
            :key="`advanced-${item.selection_key}`"
            :label="comparisonLabel(item)"
            min-width="170"
          >
            <template #default="{ row }">
              <span :class="{ 'metric-best': row.has_difference }">
                {{ formatParameter(row.values?.[item.selection_key]) }}
              </span>
            </template>
          </el-table-column>
        </el-table>

        <el-table :data="comparisonData.runtime_rows" class="mt-16" empty-text="暂无训练元信息">
          <el-table-column prop="label" label="训练元信息" min-width="140" />
          <el-table-column
            v-for="item in comparisonData.selection_rows"
            :key="`runtime-${item.selection_key}`"
            :label="comparisonLabel(item)"
            min-width="170"
            show-overflow-tooltip
          >
            <template #default="{ row }">{{ row.values?.[item.selection_key] ?? '-' }}</template>
          </el-table-column>
        </el-table>

        <div v-if="mode === 'task_trials'" class="analysis-section mt-16">
          <div class="candidate-toolbar">
            <div>
              <h4 class="section-title">AI 参数对比与优化训练</h4>
              <div class="hint-text">基于单个已完成 Trial 的 AI 调参建议，查看参数差异并直接启动优化训练。</div>
            </div>
            <div class="candidate-toolbar__actions">
              <el-button
                :loading="analysisSubmitting"
                :disabled="!selectedSingleTrial"
                @click="requestAnalysis"
              >
                {{ analysisData?.status && analysisData.status !== 'not_started' ? '重新分析' : '生成建议' }}
              </el-button>
              <el-button
                type="primary"
                :loading="hybridSubmitting"
                :disabled="!canStartHybridOptimization"
                @click="showHybridPreview"
              >
                一键优化训练
              </el-button>
            </div>
          </div>

          <el-alert
            v-if="singleTrialHintText"
            :title="singleTrialHintText"
            type="info"
            :closable="false"
            show-icon
            class="mb-16"
          />

          <template v-else>
            <div v-if="selectedSingleTrial" class="analysis-meta">
              <el-tag effect="plain">Trial {{ selectedSingleTrial.exp_no }}</el-tag>
              <el-tag effect="plain">状态: {{ analysisStatusLabel }}</el-tag>
              <el-tag v-if="analysisData?.model" effect="plain">模型: {{ analysisData.model }}</el-tag>
              <el-tag v-if="analysisData?.confidence" effect="plain">置信度: {{ analysisData.confidence }}</el-tag>
            </div>

            <el-alert
              v-if="analysisAlertText"
              :title="analysisAlertText"
              :type="analysisAlertType"
              :closable="false"
              show-icon
              class="mb-16"
            />

            <div v-loading="analysisLoading" class="analysis-body">
              <template v-if="analysisData">
                <div class="analysis-section">
                  <h4>结果摘要</h4>
                  <p>{{ analysisData.summary || '暂无摘要' }}</p>
                </div>

                <div class="analysis-section">
                  <h4>瓶颈判断</h4>
                  <p>{{ analysisData.diagnosis || '暂无诊断结果' }}</p>
                </div>

                <div class="analysis-section">
                  <h4>建议参数</h4>
                  <div v-if="analysisData.recommendations?.length" class="analysis-recommendations">
                    <div v-for="item in analysisData.recommendations" :key="`${item.parameter}-${item.direction}`" class="analysis-card">
                      <strong>{{ item.parameter }}</strong>
                      <span class="hint-text">{{ item.direction || '保持/观察' }}</span>
                      <p>{{ item.reason || '暂无原因说明' }}</p>
                      <div class="hint-text">{{ item.expected_effect || '未给出预期效果' }}</div>
                    </div>
                  </div>
                  <div v-else class="hint-text">当前没有可执行的参数级建议。</div>
                </div>

                <div v-if="analysisComparisonRows.length" class="analysis-section">
                  <h4>当前参数 vs AI 建议参数</h4>
                  <el-table :data="analysisComparisonRows" stripe class="analysis-compare-table" empty-text="当前没有参数差异">
                    <el-table-column prop="parameter" label="参数名" min-width="140" show-overflow-tooltip />
                    <el-table-column label="当前值" min-width="160">
                      <template #default="{ row }">
                        <span class="analysis-compare__current">{{ row.current_display }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column label="建议值" min-width="160">
                      <template #default="{ row }">
                        <strong class="analysis-compare__next">{{ row.next_display }}</strong>
                      </template>
                    </el-table-column>
                    <el-table-column label="变化" width="110">
                      <template #default="{ row }">
                        <el-tag :type="row.change_type" effect="light">{{ row.change_label }}</el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                </div>

                <div class="analysis-section">
                  <h4>建议下一轮配置</h4>
                  <div v-if="Object.keys(analysisData.next_config || {}).length" class="next-config-grid">
                    <el-tag
                      v-for="(value, key) in analysisData.next_config"
                      :key="`analysis-next-${String(key)}`"
                      effect="plain"
                    >
                      {{ key }} = {{ value }}
                    </el-tag>
                  </div>
                  <div v-else class="hint-text">当前没有生成下一轮配置覆盖项。</div>
                </div>

                <div v-if="analysisData.warnings?.length" class="analysis-section">
                  <h4>注意事项</h4>
                  <ul class="analysis-list">
                    <li v-for="item in analysisData.warnings" :key="item">{{ item }}</li>
                  </ul>
                </div>
              </template>
            </div>
          </template>
        </div>
      </template>
    </SectionPanel>

    <el-dialog
      v-model="hybridPreviewDialogVisible"
      title="GLM 引导 + 贝叶斯搜索预览"
      width="860px"
      append-to-body
    >
      <div v-loading="hybridPreviewLoading" class="analysis-body">
        <template v-if="hybridPreviewData">
          <div class="analysis-section">
            <h4>来源信息</h4>
            <div class="analysis-meta">
              <el-tag effect="plain">来源 Trial {{ hybridPreviewData.source_trial_id }}</el-tag>
              <el-tag effect="plain">来源计划 {{ hybridPreviewData.source_plan_id }}</el-tag>
              <el-tag effect="plain">新计划名 {{ hybridPreviewData.plan_name }}</el-tag>
            </div>
          </div>

          <div class="analysis-section">
            <h4>新计划配置</h4>
            <div class="next-config-grid">
              <el-tag effect="plain">模式 = {{ strategyLabel(hybridPreviewData.strategy) }}</el-tag>
              <el-tag effect="plain">GPU = {{ formatGpuIds(hybridPreviewData.gpu_ids) }}</el-tag>
              <el-tag effect="plain">最大并发 = {{ hybridPreviewData.max_parallel_trials }}</el-tag>
              <el-tag effect="plain">最大 Trial = {{ hybridPreviewData.max_trials ?? '-' }}</el-tag>
              <el-tag effect="plain">最大时长(分钟) = {{ hybridPreviewData.max_duration_minutes ?? '-' }}</el-tag>
            </div>
          </div>

          <div class="analysis-section">
            <h4>基础配置（已合并 AI 建议）</h4>
            <div class="next-config-grid">
              <el-tag
                v-for="(value, key) in hybridPreviewData.config"
                :key="`hybrid-config-${String(key)}`"
                effect="plain"
              >
                {{ key }} = {{ value }}
              </el-tag>
            </div>
          </div>

          <div class="analysis-section">
            <h4>搜索空间预览</h4>
            <div class="search-space-preview">
              <div
                v-for="(spec, key) in hybridPreviewData.search_space"
                :key="`hybrid-space-${String(key)}`"
                class="analysis-card"
              >
                <strong>{{ key }}</strong>
                <p>{{ formatSearchSpaceSpec(spec) }}</p>
              </div>
            </div>
          </div>

          <div v-if="hybridPreviewData.warnings?.length" class="analysis-section">
            <h4>注意事项</h4>
            <ul class="analysis-list">
              <li v-for="item in hybridPreviewData.warnings" :key="item">{{ item }}</li>
            </ul>
          </div>
        </template>
      </div>

      <template #footer>
        <el-button @click="hybridPreviewDialogVisible = false">取消</el-button>
        <el-button
          type="primary"
          :loading="hybridSubmitting"
          :disabled="!hybridPreviewData?.startable"
          @click="startHybridOptimization"
        >
          确认并启动
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'

type CompareMode = 'task_trials' | 'project_tasks'
type SelectionMode = 'best_trial' | 'latest_completed'
const STANDARD_PAGE_SIZE = 100
const TRAINING_TASK_PAGE_SIZE = 200

const route = useRoute()
const router = useRouter()

const modeOptions = [
  { label: '任务内 Trial 对比', value: 'task_trials' },
  { label: '项目内任务对比', value: 'project_tasks' },
]

const projects = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const candidateRows = ref<any[]>([])
const comparisonData = ref<any | null>(null)
const candidatesLoading = ref(false)
const comparisonLoading = ref(false)
const analysisLoading = ref(false)
const analysisSubmitting = ref(false)
const hybridPreviewDialogVisible = ref(false)
const hybridPreviewLoading = ref(false)
const hybridSubmitting = ref(false)
const hybridPreviewData = ref<any | null>(null)
const analysisData = ref<any | null>(null)
const initialized = ref(false)

const mode = ref<CompareMode>('task_trials')
const selectionMode = ref<SelectionMode>('best_trial')
const projectId = ref<number | undefined>()
const taskId = ref<number | undefined>()
const selectedKeys = ref<string[]>([])

const basicParameterRows = computed(() =>
  (comparisonData.value?.parameter_rows || []).filter((row: any) => row.category === 'basic'),
)
const advancedParameterRows = computed(() =>
  (comparisonData.value?.parameter_rows || []).filter((row: any) => row.category !== 'basic'),
)
const selectedRows = computed(() =>
  candidateRows.value.filter((row) => selectedKeys.value.includes(String(row.selection_key))),
)
const currentProjectName = computed(() =>
  projects.value.find((item) => item.id === projectId.value)?.name || '',
)
const currentTaskName = computed(() =>
  trainingTasks.value.find((item) => item.id === taskId.value)?.name || '',
)
const comparisonContextItems = computed(() => [
  { label: '当前项目', value: currentProjectName.value || '未选择' },
  { label: '模式', value: mode.value === 'task_trials' ? '任务内 Trial 对比' : '项目内任务对比' },
  { label: '当前任务', value: mode.value === 'task_trials' ? (currentTaskName.value || '未选择') : '项目级' },
  { label: '已选项', value: selectedKeys.value.length || 0 },
])
const selectedSingleTrial = computed(() =>
  mode.value === 'task_trials' && selectedRows.value.length === 1 ? selectedRows.value[0] : null,
)
const singleTrialHintText = computed(() => {
  if (mode.value !== 'task_trials' || !comparisonData.value) return ''
  if (selectedRows.value.length === 0) return '请先在上方勾选一个 Trial 并开始对比。'
  if (selectedRows.value.length > 1) return 'AI 参数对比与一键优化训练仅支持单个 Trial，请只保留一个 Trial。'
  return ''
})
const canRequestAnalysis = computed(() => selectedSingleTrial.value?.status === 'completed')
const canStartHybridOptimization = computed(() =>
  selectedSingleTrial.value?.status === 'completed'
    && analysisData.value?.status === 'completed'
    && Object.keys(analysisData.value?.next_config || {}).length > 0,
)
const analysisStatusLabel = computed(() => {
  const status = analysisData.value?.status || 'not_started'
  return ({
    not_started: '未生成',
    pending: '排队中',
    running: '分析中',
    completed: '已完成',
    failed: '失败',
    disabled: '未启用',
  } as Record<string, string>)[status] || status
})
const analysisAlertText = computed(() => {
  const status = analysisData.value?.status || 'not_started'
  if (!selectedSingleTrial.value || singleTrialHintText.value) return ''
  if (status === 'not_started') return '当前 Trial 还没有 AI 调参建议，可手动触发生成。'
  if (status === 'pending') return 'AI 调参任务已排队，稍后会自动刷新。'
  if (status === 'running') return 'AI 正在分析本轮训练结果，请稍候。'
  if (status === 'disabled') return analysisData.value?.error_message || '当前未配置有效的 LLM API Key，AI 调参功能未启用。'
  if (status === 'failed') return analysisData.value?.error_message || 'AI 调参分析失败，可重试。'
  return ''
})
const analysisAlertType = computed(() => {
  const status = analysisData.value?.status || 'not_started'
  if (status === 'failed' || status === 'disabled') return 'warning'
  return 'info'
})
const analysisComparisonRows = computed(() => {
  const currentConfig = selectedSingleTrial.value?.config || {}
  const nextConfig = analysisData.value?.next_config || {}

  return Object.entries(nextConfig).map(([parameter, nextValue]) => {
    const currentValue = currentConfig[parameter]
    const change = resolveParameterChange(currentValue, nextValue)
    return {
      parameter,
      current_value: currentValue,
      next_value: nextValue,
      current_display: formatParameterValue(currentValue),
      next_display: formatParameterValue(nextValue),
      change_label: change.label,
      change_type: change.type,
    }
  })
})

const parseRouteNumber = (value: unknown) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

const trainingModeLabel = (value?: string) => {
  if (value === 'finetune') return '微调'
  if (value === 'distill') return '蒸馏'
  if (value === 'standard') return '普通训练'
  return value || '-'
}

const formatMetric = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '-'
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return String(value)
  return numeric.toFixed(4).replace(/0+$/, '').replace(/\.$/, '')
}

const formatParameter = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '默认'
  if (Array.isArray(value)) return value.length ? value.join(', ') : '默认'
  if (typeof value === 'number') return formatMetric(value)
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  return String(value)
}

const comparisonLabel = (item: any) => {
  if (mode.value === 'task_trials') {
    return [item.plan_name, item.exp_no].filter(Boolean).join(' / ')
  }
  return item.task_name || item.title || '-'
}

const strategyLabel = (strategy: string) => ({
  single: '单次训练',
  grid_search: '网格搜索',
  random_search: '随机搜索',
  bayes_search: '贝叶斯优化',
  glm_bayes_search: 'GLM+Bayes',
}[strategy] || strategy)

const formatGpuIds = (gpuIds?: number[]) => {
  if (!gpuIds || gpuIds.length === 0) return '-'
  return gpuIds.join(',')
}

const formatSearchSpaceSpec = (spec: any) => {
  if (Array.isArray(spec)) return spec.join(', ')
  if (!spec || typeof spec !== 'object') return String(spec)
  if (Array.isArray(spec.values)) return `候选值: ${spec.values.join(', ')}`
  if (Array.isArray(spec.choices)) return `候选值: ${spec.choices.join(', ')}`
  if (spec.type === 'int' || spec.type === 'float') {
    const stepText = spec.step !== undefined ? `, step=${spec.step}` : ''
    const logText = spec.log ? ', log=true' : ''
    return `[${spec.min}, ${spec.max}]${stepText}${logText}`
  }
  return JSON.stringify(spec)
}

const formatParameterValue = (value: any) => {
  if (value === undefined) return '-'
  if (value === null) return 'null'
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  if (Array.isArray(value)) return value.map((item) => formatParameterValue(item)).join(', ')
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

const resolveParameterChange = (currentValue: any, nextValue: any) => {
  if (currentValue === undefined) {
    return { label: '新增', type: 'success' as const }
  }
  if (typeof currentValue === 'number' && typeof nextValue === 'number') {
    if (nextValue > currentValue) return { label: '提升', type: 'warning' as const }
    if (nextValue < currentValue) return { label: '降低', type: 'danger' as const }
    return { label: '保持', type: 'info' as const }
  }
  if (currentValue === nextValue) {
    return { label: '保持', type: 'info' as const }
  }
  return { label: '修改', type: 'primary' as const }
}

const syncRoute = () => {
  const query: Record<string, string> = {
    mode: mode.value,
  }
  if (projectId.value) query.project_id = String(projectId.value)
  if (mode.value === 'task_trials' && taskId.value) query.task_id = String(taskId.value)
  if (mode.value === 'project_tasks') query.selection_mode = selectionMode.value
  router.replace({ path: route.path, query })
}

const loadProjects = async () => {
  const response = await api.project.getList({ page_size: STANDARD_PAGE_SIZE })
  projects.value = response.data.items || []
}

const loadTasks = async (nextProjectId?: number) => {
  trainingTasks.value = []
  if (!nextProjectId) return
  const response = await api.training_tasks.getList({ project_id: nextProjectId, page_size: TRAINING_TASK_PAGE_SIZE })
  trainingTasks.value = response.data.items || []
}

const loadCandidates = async () => {
  candidateRows.value = []
  comparisonData.value = null
  selectedKeys.value = []
  if (!projectId.value) return
  candidatesLoading.value = true
  try {
    if (mode.value === 'task_trials') {
      if (!taskId.value) return
      const response = await api.experimentComparison.getTaskTrials({ task_id: taskId.value, status: 'completed' })
      candidateRows.value = response.data || []
      return
    }
    const response = await api.experimentComparison.getProjectTasks({
      project_id: projectId.value,
      selection_mode: selectionMode.value,
    })
    candidateRows.value = response.data || []
  } finally {
    candidatesLoading.value = false
  }
}

const applyRouteState = async () => {
  mode.value = route.query.mode === 'project_tasks' ? 'project_tasks' : 'task_trials'
  selectionMode.value = route.query.selection_mode === 'latest_completed' ? 'latest_completed' : 'best_trial'
  projectId.value = parseRouteNumber(route.query.project_id) ?? projects.value[0]?.id
  await loadTasks(projectId.value)
  if (mode.value === 'task_trials') {
    taskId.value = parseRouteNumber(route.query.task_id) ?? trainingTasks.value[0]?.id
  } else {
    taskId.value = undefined
  }
  await loadCandidates()
  initialized.value = true
}

const toggleSelection = (row: any) => {
  const key = String(row.selection_key)
  if (selectedKeys.value.includes(key)) {
    selectedKeys.value = selectedKeys.value.filter((item) => item !== key)
    return
  }
  if (selectedKeys.value.length >= 5) {
    ElMessage.warning('最多只能选择 5 项进行对比')
    return
  }
  selectedKeys.value = [...selectedKeys.value, key]
}

const isSelectionDisabled = (row: any) => {
  if (selectedKeys.value.includes(row.selection_key)) return false
  if (mode.value === 'project_tasks' && !row.trial_id) return true
  return selectedKeys.value.length >= 5
}

const clearSelection = () => {
  selectedKeys.value = []
  comparisonData.value = null
  analysisData.value = null
}

const runComparison = async () => {
  if (selectedKeys.value.length === 0) return
  const selectedRows = candidateRows.value.filter((row) => selectedKeys.value.includes(row.selection_key))
  comparisonLoading.value = true
  try {
    if (mode.value === 'task_trials') {
      const response = await api.experimentComparison.compareTaskTrials({
        trial_ids: selectedRows.map((row) => Number(row.trial_id)),
      })
      comparisonData.value = response.data
      return
    }
    const response = await api.experimentComparison.compareProjectTasks({
      task_ids: selectedRows.map((row) => Number(row.task_id)),
      selection_mode: selectionMode.value,
    })
    comparisonData.value = response.data
  } finally {
    comparisonLoading.value = false
  }
}

const handleProjectChange = async () => {
  taskId.value = undefined
  await loadTasks(projectId.value)
  if (mode.value === 'task_trials') {
    taskId.value = trainingTasks.value[0]?.id
  }
  syncRoute()
  await loadCandidates()
}

const handleModeChange = async () => {
  if (mode.value === 'task_trials' && !taskId.value) {
    taskId.value = trainingTasks.value[0]?.id
  }
  if (mode.value === 'project_tasks') {
    taskId.value = undefined
  }
  syncRoute()
  await loadCandidates()
}

const handleTaskChange = async () => {
  syncRoute()
  await loadCandidates()
}

const handleProjectTaskModeChange = async () => {
  syncRoute()
  await loadCandidates()
}

const openTraining = () => {
  if (!projectId.value) return
  router.push({
    path: '/training',
    query: {
      project_id: String(projectId.value),
      ...(taskId.value ? { task_id: String(taskId.value) } : {}),
    },
  })
}

const openTrainingReport = () => {
  if (!projectId.value || !taskId.value) return
  router.push({
    path: '/analysis/training-report',
    query: {
      project_id: String(projectId.value),
      task_id: String(taskId.value),
    },
  })
}

const openModelScoring = () => {
  if (!projectId.value) return
  router.push({
    path: '/analysis/model-scoring',
    query: {
      project_id: String(projectId.value),
      ...(taskId.value ? { task_id: String(taskId.value) } : {}),
    },
  })
}

const fetchAnalysis = async (trialId: number) => {
  const response = await api.trials.getAnalysis(trialId)
  analysisData.value = response.data
}

const requestAnalysis = async () => {
  if (!selectedSingleTrial.value || !canRequestAnalysis.value) return
  analysisSubmitting.value = true
  try {
    await api.trials.createAnalysis(selectedSingleTrial.value.trial_id)
    analysisData.value = {
      ...(analysisData.value || {}),
      trial_id: selectedSingleTrial.value.trial_id,
      plan_id: selectedSingleTrial.value.plan_id,
      project_id: selectedSingleTrial.value.project_id,
      status: 'pending',
      error_message: '',
    }
    ElMessage.success('AI 调参分析任务已提交')
  } finally {
    analysisSubmitting.value = false
  }
}

const showHybridPreview = async () => {
  if (!selectedSingleTrial.value) return
  hybridPreviewLoading.value = true
  hybridPreviewDialogVisible.value = true
  try {
    const response = await api.trials.getHybridOptimizationPreview(selectedSingleTrial.value.trial_id)
    hybridPreviewData.value = response.data
  } catch (error: any) {
    hybridPreviewDialogVisible.value = false
    ElMessage.error(error?.response?.data?.detail || '混合优化预览加载失败')
  } finally {
    hybridPreviewLoading.value = false
  }
}

const startHybridOptimization = async () => {
  if (!selectedSingleTrial.value) return
  hybridSubmitting.value = true
  try {
    const response = await api.trials.startHybridOptimization(selectedSingleTrial.value.trial_id)
    hybridPreviewData.value = response.data
    hybridPreviewDialogVisible.value = false
    ElMessage.success(`混合优化计划已启动：${response.data?.plan_name || response.data?.created_plan_id}`)
    await router.push({
      path: '/training',
      query: {
        project_id: String(response.data?.project_id || selectedSingleTrial.value.project_id),
        ...(response.data?.task_id ? { task_id: String(response.data.task_id) } : {}),
      },
    })
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '启动混合优化失败')
  } finally {
    hybridSubmitting.value = false
  }
}

watch(
  () => route.fullPath,
  async () => {
    if (!initialized.value) return
    await applyRouteState()
  },
)

watch(
  () => [mode.value, selectedSingleTrial.value?.trial_id, comparisonData.value?.total_selected] as const,
  async ([currentMode, selectedTrialId]) => {
    analysisData.value = null
    if (currentMode !== 'task_trials' || !comparisonData.value || !selectedTrialId || selectedRows.value.length !== 1) return
    analysisLoading.value = true
    try {
      await fetchAnalysis(Number(selectedTrialId))
    } finally {
      analysisLoading.value = false
    }
  },
  { immediate: false },
)

watch(hybridPreviewDialogVisible, (visible) => {
  if (!visible) {
    hybridPreviewLoading.value = false
    hybridSubmitting.value = false
    hybridPreviewData.value = null
  }
})

onMounted(async () => {
  await loadProjects()
  await applyRouteState()
})
</script>

<style scoped>
.mt-16 {
  margin-top: 16px;
}

.toolbar-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.toolbar-item {
  margin-bottom: 0;
}

.toolbar-hint {
  margin-top: 16px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.candidate-toolbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
  margin-bottom: 16px;
}

.candidate-toolbar__actions {
  display: flex;
  gap: 12px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 16px;
}

.summary-card,
.selected-card {
  background: #111827;
  border: 1px solid #243140;
  border-radius: 16px;
  padding: 16px;
  color: #e5eef9;
}

.summary-card__label {
  display: block;
  color: #9fb2c8;
  font-size: 13px;
}

.summary-card__value {
  display: block;
  margin-top: 8px;
  line-height: 1.5;
}

.section-title {
  margin: 0 0 4px;
}

.selected-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}

.selected-card__title {
  font-weight: 700;
}

.selected-card__meta {
  margin-top: 8px;
  color: #9fb2c8;
  font-size: 13px;
}

.selected-card__metrics {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 12px;
  color: #dbe7f4;
}

.metric-best {
  color: #14f1d9;
  font-weight: 700;
}

.analysis-section {
  margin-top: 16px;
}

.analysis-section h4 {
  margin: 0 0 12px;
}

.analysis-meta {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.analysis-body {
  min-height: 120px;
}

.analysis-recommendations,
.search-space-preview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}

.analysis-card {
  background: #111827;
  border: 1px solid #243140;
  border-radius: 12px;
  padding: 14px;
  color: #e5eef9;
}

.analysis-card p {
  margin: 8px 0 0;
  line-height: 1.6;
}

.analysis-list {
  margin: 0;
  padding-left: 18px;
  color: #dbe7f4;
}

.next-config-grid {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.analysis-compare-table {
  margin-top: 8px;
}

.analysis-compare__current {
  color: #9fb2c8;
}

.analysis-compare__next {
  color: #14f1d9;
}

.mb-16 {
  margin-bottom: 16px;
}

@media (max-width: 1200px) {
  .toolbar-grid,
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .toolbar-grid,
  .summary-grid {
    grid-template-columns: 1fr;
  }

  .candidate-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .candidate-toolbar__actions {
    justify-content: flex-end;
  }
}
</style>
