<template>
  <div class="training-view">
    <PageHeader v-if="!currentProjectId" :title="pageTitle" :subtitle="pageSubtitle" :description="pageDescription">
      <template #actions>
        <div class="header-actions">
          <el-button type="primary" @click="router.push('/projects')">项目中心</el-button>
        </div>
      </template>
    </PageHeader>

    <template v-if="!currentProjectId">
      <SectionPanel title="按训练项目分类" :loading="trainingCenterLoading">
        <template #headerExtra>
          <el-input v-model="trainingProjectKeyword" placeholder="搜索训练项目" clearable style="width: 240px" />
        </template>

        <div class="training-project-grid">
          <button
            v-for="item in filteredTrainingProjectOverview"
            :key="`training-project-${item.project_id}`"
            class="training-project-card"
            type="button"
            @click="openTrainingProject(item.project_id)"
          >
            <div class="training-project-card__header">
              <div>
                <div class="training-project-card__title">{{ item.project_name }}</div>
                <div class="training-project-card__subtitle">{{ item.task_type || '未设置任务类型' }}</div>
              </div>
              <el-tag :type="item.running_trial_count ? 'success' : 'info'" effect="plain">
                {{ item.running_trial_count ? '训练中' : item.status || 'idle' }}
              </el-tag>
            </div>

            <div class="training-project-card__stats">
              <div class="training-project-stat"><span>任务</span><strong>{{ item.task_count }}</strong></div>
              <div class="training-project-stat"><span>计划</span><strong>{{ item.plan_count }}</strong></div>
              <div class="training-project-stat"><span>Trial</span><strong>{{ item.trial_count }}</strong></div>
              <div class="training-project-stat"><span>运行中</span><strong>{{ item.running_trial_count }}</strong></div>
              <div class="training-project-stat"><span>完成</span><strong>{{ item.completed_trial_count }}</strong></div>
              <div class="training-project-stat"><span>最佳 mAP50</span><strong>{{ formatMetric(item.best_map50) }}</strong></div>
            </div>

            <div class="training-project-card__footer">
              <span>失败 {{ item.failed_trial_count }}</span>
              <span>{{ formatDateTime(item.updated_at) || '-' }}</span>
            </div>
          </button>

          <div v-if="!filteredTrainingProjectOverview.length" class="empty-training-projects">
            暂无训练项目，请先创建项目和训练任务。
          </div>
        </div>
      </SectionPanel>
    </template>

    <template v-else>

    <div class="project-toolbar">
      <div class="project-toolbar__selectors">
        <label class="project-toolbar__field">
          <span class="project-toolbar__label">项目</span>
          <el-select
            :model-value="currentProjectId ?? undefined"
            placeholder="选择项目"
            class="project-toolbar__select"
            :disabled="projects.length === 0 || projectSelectionLocked"
            @change="handleProjectContextChange"
          >
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </label>
        <label class="project-toolbar__field">
          <span class="project-toolbar__label">任务</span>
          <el-select
            :model-value="currentTaskId ?? undefined"
            placeholder="选择任务"
            class="project-toolbar__select"
            :disabled="trainingTasks.length === 0"
            @change="handleTaskContextChange"
          >
            <el-option v-for="task in trainingTasks" :key="task.id" :label="task.name" :value="task.id" />
          </el-select>
        </label>
      </div>
      <div class="project-toolbar__controls">
        <el-button :disabled="!currentProjectId" @click="openCreateTaskDialog">新建训练任务</el-button>
        <el-button :disabled="!currentTaskId" @click="openEditTaskDialog">编辑任务</el-button>
        <el-button type="primary" :disabled="!currentTaskId" @click="openCreateDialog">新建训练计划</el-button>
        <div class="project-toolbar__refresh">
          <el-tag :type="autoRefresh ? 'success' : 'info'" effect="plain">
            {{ autoRefresh ? `刷新 ${refreshIntervalSec}s` : '已暂停' }}
          </el-tag>
          <el-button text @click="toggleAutoRefresh">
            {{ autoRefresh ? '暂停' : '恢复' }}
          </el-button>
        </div>
      </div>
    </div>

    <SectionPanel title="任务级持续 AI 自动调优" :loading="projectAutoTuneLoading">
      <div v-if="currentTaskId" class="auto-tune-panel">
        <div class="auto-tune-channel-grid">
          <article
            v-for="item in AUTO_TUNE_CHANNEL_META"
            :key="item.key"
            class="auto-tune-channel-card"
            :class="`auto-tune-channel-card--${item.key}`"
          >
            <div class="auto-tune-channel-card__head">
              <div>
                <el-tag :type="item.tagType" effect="dark" size="small">{{ item.badge }}</el-tag>
                <h4>{{ item.title }}</h4>
                <p>{{ item.description }}</p>
              </div>
              <el-switch
                :model-value="Boolean(getAutoTuneConfig(item.key).enabled)"
                :loading="projectAutoTuneSwitchingChannel === item.key"
                inline-prompt
                active-text="开启"
                inactive-text="关闭"
                @change="(enabled) => handleProjectAutoTuneSwitch(item.key, Boolean(enabled))"
              />
            </div>
            <div class="auto-tune-stats auto-tune-stats--compact">
              <div class="monitor-card">
                <span class="monitor-label">状态</span>
                <strong class="monitor-value">{{ autoTuneStatusLabel(item.key) }}</strong>
              </div>
              <div class="monitor-card">
                <span class="monitor-label">轮次</span>
                <strong class="monitor-value">{{ getAutoTuneState(item.key).round ?? 0 }}</strong>
              </div>
              <div class="monitor-card">
                <span class="monitor-label">最佳 mAP50</span>
                <strong class="monitor-value">{{ getAutoTuneState(item.key).best_map50 ?? '-' }}</strong>
              </div>
            </div>
            <div class="auto-tune-meta">
              <el-tag effect="plain">最新计划: {{ getAutoTuneState(item.key).latest_generated_plan_id || '-' }}</el-tag>
              <el-tag effect="plain">基线 Trial: {{ getAutoTuneState(item.key).baseline_trial_id || '-' }}</el-tag>
              <el-tag effect="plain">无提升: {{ getAutoTuneState(item.key).no_improve_rounds_count ?? 0 }}</el-tag>
            </div>
            <el-alert
              :title="autoTuneStatusMessage(item.key)"
              :type="autoTuneAlertType(item.key)"
              :closable="false"
              show-icon
              class="mb-16"
            />
            <div class="auto-tune-panel__actions">
              <el-button :disabled="!projectAutoTune" @click="openProjectAutoTuneDialog(item.key)">设置</el-button>
              <el-button
                type="primary"
                plain
                :disabled="!getAutoTuneConfig(item.key).enabled"
                :loading="projectAutoTuneRunningChannel === item.key"
                @click="runNextProjectAutoTune(item.key)"
              >
                立即生成下一轮
              </el-button>
            </div>
            <div v-if="getAutoTuneDecision(item.key)" class="analysis-section auto-tune-decision-card">
              <div class="analysis-meta">
                <el-tag effect="plain">轮次 {{ getAutoTuneDecision(item.key)?.round || '-' }}</el-tag>
                <el-tag effect="plain">状态 {{ getAutoTuneDecision(item.key)?.status || '-' }}</el-tag>
                <el-tag effect="plain">生成计划 {{ getAutoTuneDecision(item.key)?.generated_plan_id || '-' }}</el-tag>
              </div>
              <p class="auto-tune-summary">{{ getAutoTuneDecision(item.key)?.summary || '暂无决策摘要' }}</p>
              <div v-if="Object.keys(getAutoTuneDecision(item.key)?.recommended_config || {}).length" class="next-config-grid mt-16">
                <el-tag
                  v-for="(value, key) in getAutoTuneDecision(item.key)?.recommended_config"
                  :key="`task-auto-tune-${item.key}-${String(key)}`"
                  effect="plain"
                >
                  {{ key }} = {{ value }}
                </el-tag>
              </div>
            </div>
          </article>
        </div>
      </div>
      <div v-else class="hint-text">请选择训练任务后再设置任务级持续 AI 自动调优。</div>
    </SectionPanel>

    <div class="monitor-grid">
      <div class="monitor-card">
        <span class="monitor-label">当前计划</span>
        <strong class="monitor-value">{{ activePlan?.name || '未选择' }}</strong>
      </div>
      <div class="monitor-card">
        <span class="monitor-label">计划进度</span>
        <strong class="monitor-value">{{ activePlanProgress }}</strong>
      </div>
      <div class="monitor-card">
        <span class="monitor-label">活动 Trial</span>
        <strong class="monitor-value">{{ activeTrialCount }}</strong>
      </div>
      <div class="monitor-card">
        <span class="monitor-label">最近刷新</span>
        <strong class="monitor-value">{{ lastRefreshText }}</strong>
      </div>
    </div>

    <SectionPanel title="训练计划" :loading="loading || trialsLoading">
      <div class="training-plan-toolbar">
        <div class="training-plan-toolbar__summary">
          <strong>{{ currentTask ? '计划与 Trials' : '训练计划' }}</strong>
          <span>
            共 {{ trainingPlanRows.length }} 条
            <template v-if="activeTrialCount">，运行中 {{ activeTrialCount }} 条</template>
          </span>
        </div>
        <div class="training-plan-toolbar__controls">
          <span class="hint-text">每页</span>
          <el-segmented
            v-model="trainingPlanPageSize"
            :options="trainingPlanPageSizeOptions"
            size="small"
          />
        </div>
      </div>
      <el-table
        row-key="row_key"
        class="plans-table"
        size="small"
        :data="paginatedTrainingPlanRows"
        :empty-text="currentTask ? '当前任务暂无训练计划' : currentProject ? '当前项目暂无训练任务，请先创建任务' : '暂无项目，请先创建项目'"
        @row-click="handleTrainingPlanRowClick"
      >
        <el-table-column label="计划 / Trial" min-width="205" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="plan-title-cell">
              <div class="plan-title-cell__main">
                <strong :title="row.plan.name">{{ row.plan.name }}</strong>
                <el-tag v-if="row.plan.source_type === 'project_auto_tune'" type="success" effect="light" size="small">AI Auto</el-tag>
                <el-tag v-if="isDinoStrategyEnabled(row.plan)" class="dino-mini-tag" effect="dark" size="small">DINO</el-tag>
              </div>
              <span v-if="row.trial" class="trial-subtitle">{{ row.trial.exp_no || `Trial #${row.trial.id}` }}</span>
              <span v-else class="trial-subtitle is-empty">暂无 Trial</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="类型/资源" min-width="145">
          <template #default="{ row }">
            <div class="plan-meta-cell">
              <span>{{ trainingModeLabel(row.trial?.training_mode || row.plan.training_mode) }} · {{ strategyLabel(row.plan.strategy) }}</span>
              <span>GPU {{ row.trial ? formatTrialGpu(row.trial) : formatGpuIds(row.plan.gpu_ids) }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="数据/链路" min-width="270">
          <template #default="{ row }">
            <div class="plan-flow-cell">
              <span :title="formatPlanDatasetLabel(row.plan)">{{ formatPlanDatasetLabel(row.plan) }}</span>
              <strong
                v-if="row.plan.training_mode === 'distill'"
                :title="formatPlanDistillFlow(row.plan)"
              >
                {{ formatPlanDistillFlow(row.plan) }}
              </strong>
              <span v-else :title="row.trial?.lineage_summary || row.plan.lineage_summary || formatPlanStudentLabel(row.plan)">
                {{ row.trial?.lineage_summary || row.plan.lineage_summary || formatPlanStudentLabel(row.plan) }}
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="118">
          <template #default="{ row }">
            <div class="plan-status-cell">
              <StatusTag
                :status="row.trial ? getTrialStatus(row.trial) : mapPlanStatus(row.plan.status)"
                :label="row.trial ? getTrialStatus(row.trial) : row.plan.status"
              />
              <el-tag v-if="row.trial?.oom_retry_count" :type="getTrialOomTagType(row.trial)" effect="plain" size="small">
                {{ getTrialOomLabel(row.trial) }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="结果/进度" min-width="185">
          <template #default="{ row }">
            <div class="plan-result-cell">
              <span>mAP50 {{ row.trial ? (row.trial.map50 ?? '-') : (row.plan.best_map50 ?? '-') }}</span>
              <el-progress
                :percentage="row.trial ? getTrialProgressPercent(row.trial) : getPlanProgressPercent(row.plan)"
                :status="row.trial ? (getTrialStatus(row.trial) === 'completed' ? 'success' : getTrialStatus(row.trial) === 'failed' ? 'exception' : undefined) : row.plan.status === 'completed' ? 'success' : undefined"
                :stroke-width="8"
                :show-text="false"
              />
              <span class="progress-text">
                {{ row.trial ? getTrialProgressLabel(row.trial) : `${row.plan.completed_trials || 0}/${row.plan.total_trials || 0}` }}
              </span>
              <span v-if="row.trial && getTrialMessage(row.trial) !== '-'" class="training-row-message" :class="row.trial.error_message ? 'error-text' : 'hint-text'">
                {{ getTrialMessage(row.trial) }}
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column width="220" align="right">
          <template #default="{ row }">
            <div class="plan-actions">
              <el-button v-if="row.trial" text size="small" @click.stop="showLogs(row.trial.id)">日志</el-button>
              <el-button text size="small" @click.stop="showPlanConfig(row.plan)">配置</el-button>
              <el-button v-if="canStartTrainingRow(row)" text size="small" type="primary" @click.stop="startTrainingRow(row)">
                {{ getTrainingRowStartLabel(row) }}
              </el-button>
              <el-button v-if="row.plan.status === 'running' && !row.trial" text size="small" type="danger" @click.stop="stopPlan(row.plan.id)">暂停</el-button>
              <el-button v-if="row.trial && isTrialCancellable(row.trial)" text size="small" type="danger" @click.stop="cancelTrial(row.trial.id)">停止</el-button>
              <el-dropdown trigger="click" @command="(command) => handleTrainingRowMoreCommand(command, row)">
                <span class="plan-actions__dropdown-trigger" @click.stop>
                  <el-button text size="small" :loading="deletingPlanId === row.plan.id || deletingTrialId === row.trial?.id">更多</el-button>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item v-if="canStartTrainingRow(row)" command="start-row">
                      {{ getTrainingRowStartLabel(row) }}
                    </el-dropdown-item>
                    <el-dropdown-item v-if="row.trial" command="analysis">AI 建议</el-dropdown-item>
                    <el-dropdown-item v-if="row.trial" command="finetune" :disabled="getTrialStatus(row.trial) !== 'completed'">发起微调</el-dropdown-item>
                    <el-dropdown-item v-if="row.trial" command="distill" :disabled="getTrialStatus(row.trial) !== 'completed'">发起蒸馏</el-dropdown-item>
                    <el-dropdown-item
                      :command="row.trial ? 'delete-trial' : 'delete-plan'"
                      class="danger-dropdown-item"
                      :divided="Boolean(row.trial)"
                      :disabled="row.trial ? (!canDeleteTrialRecord(row.trial) || deletingTrialId === row.trial.id) : deletingPlanId === row.plan.id"
                    >
                      {{ row.trial ? '删除本次记录' : '删除计划' }}
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="trainingPlanPageSize !== 'all' && trainingPlanRows.length > Number(trainingPlanPageSize)" class="training-plan-pagination">
        <el-pagination
          v-model:current-page="trainingPlanPage"
          background
          layout="prev, pager, next"
          :page-size="Number(trainingPlanPageSize)"
          :total="trainingPlanRows.length"
        />
      </div>
    </SectionPanel>

    <SectionPanel title="任务排行榜" class="mt-16" :loading="taskLeaderboardLoading">
      <div class="leaderboard-toolbar">
        <div class="leaderboard-caption">对比当前训练任务下多个 completed Trial 的指标、参数和训练元信息。</div>
        <el-button :disabled="!currentTaskId || filteredTaskLeaderboard.length === 0" @click="openTaskExperimentComparison">
          任务实验对比
        </el-button>
      </div>
      <el-table
        row-key="trial_id"
        :data="filteredTaskLeaderboard"
        empty-text="当前任务暂无可排名结果"
        :row-class-name="getTaskLeaderboardRowClassName"
        @row-click="handleTaskLeaderboardRowClick"
      >
        <el-table-column prop="rank" label="#" width="60" />
        <el-table-column prop="plan_name" label="训练计划" min-width="180" />
        <el-table-column label="搜索策略" width="120">
          <template #default="{ row }">{{ strategyLabel(row.strategy) }}</template>
        </el-table-column>
        <el-table-column label="训练类型" width="110">
          <template #default="{ row }">{{ trainingModeLabel(row.training_mode) }}</template>
        </el-table-column>
        <el-table-column prop="exp_no" label="Trial" min-width="110" />
        <el-table-column prop="lineage_summary" label="来源" min-width="180" show-overflow-tooltip />
        <el-table-column prop="map50" label="mAP50" width="100" />
        <el-table-column prop="precision" label="Precision" width="100" />
        <el-table-column prop="recall" label="Recall" width="100" />
        <el-table-column label="完成时间" min-width="170">
          <template #default="{ row }">{{ formatDateTime(row.finished_at) }}</template>
        </el-table-column>
      </el-table>
    </SectionPanel>

    <el-dialog v-model="taskDialogVisible" :title="taskDialogMode === 'edit' ? '编辑训练任务' : '新建训练任务'" width="720px">
      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="所属项目">
            <el-input :model-value="currentProject?.name || '-'" disabled />
          </el-form-item>
          <el-form-item label="任务名称">
            <el-input v-model="taskForm.name" placeholder="例如：安全帽-yolo26m" />
          </el-form-item>
        </div>
        <el-form-item label="任务说明">
          <el-input v-model="taskForm.description" type="textarea" :rows="3" placeholder="说明当前任务绑定的数据集版本、学生模型路线或目标" />
        </el-form-item>
        <div class="form-grid">
          <el-form-item label="默认数据集版本">
            <el-select v-model="taskForm.dataset_version_id" style="width: 100%">
              <el-option v-for="version in datasetVersions" :key="version.id" :label="`${version.dataset_name} / ${version.version}`" :value="version.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="默认基础模型">
            <el-select v-model="taskForm.base_model_id" style="width: 100%">
              <el-option v-for="model in baseModels" :key="model.id" :label="model.display_name" :value="model.id" />
            </el-select>
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="taskDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="taskSubmitting" @click="saveTask">
          {{ taskDialogMode === 'edit' ? '保存' : '创建' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="dialogVisible" title="新建训练计划" width="880px">
      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="当前项目">
            <el-input :model-value="currentProject?.name || '-'" disabled />
          </el-form-item>
          <el-form-item label="当前任务">
            <el-input :model-value="currentTask?.name || '-'" disabled />
          </el-form-item>
        </div>

        <div class="form-grid">
          <el-form-item label="计划名称">
            <el-input v-model="planForm.name" />
          </el-form-item>
          <el-form-item label="训练类型">
            <el-select v-model="planForm.training_mode" style="width: 100%">
              <el-option v-for="option in TRAINING_MODE_OPTIONS" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>
          </el-form-item>
        </div>

        <div class="form-grid">
          <el-form-item label="任务默认数据集版本">
            <el-input :model-value="currentTaskDatasetLabel" disabled />
          </el-form-item>
          <el-form-item label="任务默认基础模型">
            <el-input :model-value="currentTaskBaseModelLabel" disabled />
          </el-form-item>
        </div>

        <div class="form-grid">
          <el-form-item label="搜索策略">
            <el-select v-model="planForm.strategy" style="width: 100%">
              <el-option v-for="option in availableStrategyOptions" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>
          </el-form-item>
          <el-form-item label="GPU">
            <el-select v-model="planForm.gpu_ids" multiple collapse-tags collapse-tags-tooltip style="width: 100%">
              <el-option
                v-for="gpu in gpuOptions"
                :key="gpu.id"
                :label="formatGpuOption(gpu)"
                :value="gpu.id"
              />
            </el-select>
          </el-form-item>
        </div>

        <el-alert
          :title="strategyGpuHint"
          type="info"
          show-icon
          :closable="false"
          class="mb-16"
        />

        <div v-if="planForm.training_mode === 'finetune'" class="form-grid">
          <el-form-item label="初始化权重来源">
            <el-select v-model="planForm.init_source_type" style="width: 100%">
              <el-option label="基础模型" value="base_model" />
              <el-option label="历史 Trial best.pt" value="trial_artifact" />
            </el-select>
          </el-form-item>
          <el-form-item label="冻结策略">
            <el-select v-model="planForm.freeze_mode" style="width: 100%">
              <el-option v-for="option in FREEZE_MODE_OPTIONS" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item v-if="planForm.training_mode === 'finetune' && planForm.init_source_type === 'trial_artifact'" label="初始化 Trial">
          <el-select v-model="planForm.init_source_trial_id" filterable style="width: 100%">
            <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
          </el-select>
        </el-form-item>

        <el-form-item v-if="planForm.training_mode === 'finetune' && planForm.freeze_mode === 'custom'" label="自定义冻结层">
          <el-input v-model="planForm.freeze_layers_text" placeholder="输入层索引，逗号分隔，例如 0,1,2,3" />
        </el-form-item>

        <div v-if="planForm.training_mode === 'distill'" class="form-grid">
          <el-form-item label="Teacher 来源">
            <el-select v-model="planForm.teacher_source_type" style="width: 100%">
              <el-option label="项目最佳 Trial" value="project_best" />
              <el-option label="历史 Trial" value="trial_artifact" />
              <el-option label="基础模型" value="base_model" />
            </el-select>
          </el-form-item>
          <el-form-item label="Student 初始化来源">
            <el-select v-model="planForm.init_source_type" style="width: 100%">
              <el-option label="基础模型" value="base_model" />
              <el-option label="历史 Trial best.pt" value="trial_artifact" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item v-if="planForm.training_mode === 'distill' && planForm.teacher_source_type === 'trial_artifact'" label="Teacher Trial">
          <el-select v-model="planForm.teacher_trial_id" filterable style="width: 100%">
            <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
          </el-select>
        </el-form-item>

        <el-form-item v-if="planForm.training_mode === 'distill' && planForm.teacher_source_type === 'base_model'" label="Teacher 基础模型">
          <el-select v-model="planForm.teacher_base_model_id" style="width: 100%">
            <el-option v-for="model in baseModels.filter((item) => item.architecture === 'yolo26')" :key="model.id" :label="model.display_name" :value="model.id" />
          </el-select>
        </el-form-item>

        <el-form-item v-if="planForm.training_mode === 'distill' && planForm.init_source_type === 'trial_artifact'" label="Student 初始化 Trial">
          <el-select v-model="planForm.init_source_trial_id" filterable style="width: 100%">
            <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
          </el-select>
        </el-form-item>

        <div v-if="planForm.training_mode === 'distill'" class="distill-flow-card">
          <div class="distill-flow-card__header">
            <div>
              <strong>蒸馏发起确认</strong>
              <div class="hint-text">确认 teacher、student 和数据集后再创建计划，避免不知道“谁蒸馏谁”。</div>
            </div>
            <el-tag type="warning" effect="light">Teacher -> Student</el-tag>
          </div>
          <div class="distill-flow">
            <div class="distill-flow__node">
              <span>Teacher</span>
              <strong>{{ planFormTeacherLabel }}</strong>
              <small>只提供软目标，不更新权重</small>
            </div>
            <div class="distill-flow__arrow">蒸馏到</div>
            <div class="distill-flow__node">
              <span>Student</span>
              <strong>{{ planFormStudentLabel }}</strong>
              <small>{{ planFormStudentInitHint }}</small>
            </div>
            <div class="distill-flow__node distill-flow__node--dataset">
              <span>训练数据</span>
              <strong>{{ planFormDatasetLabel }}</strong>
              <small>来自当前训练任务的默认数据集版本</small>
            </div>
          </div>
          <el-alert
            title="项目最佳 Trial 不是固定 ID：启动时会按当前项目 completed Trial 的 mAP50 选择最佳权重。若要固定 teacher，请选择历史 Trial。"
            type="info"
            :closable="false"
            show-icon
            class="distill-flow-card__alert"
          />
        </div>

        <div v-if="planForm.training_mode === 'distill'" class="form-grid">
          <el-form-item label="蒸馏损失权重">
            <el-input-number v-model="planForm.distill_config.distill_loss_weight" :min="0" :step="0.1" style="width: 100%" />
          </el-form-item>
          <el-form-item label="Temperature">
            <el-input-number v-model="planForm.distill_config.temperature" :min="0.1" :step="0.1" style="width: 100%" />
          </el-form-item>
        </div>

        <el-alert
          v-if="planForm.strategy === 'glm_bayes_search'"
          title="混合模式固定为单并发运行：每完成一个 Trial 后，系统会等待 AI 建议落库，再收缩搜索空间并继续 Bayes 搜索。"
          type="warning"
          show-icon
          :closable="false"
          class="mb-16"
        />

        <div class="form-grid" v-if="planForm.strategy !== 'single'">
          <el-form-item label="最大并发 Trial">
            <el-input-number v-model="planForm.max_parallel_trials" :min="1" :max="Math.max(planForm.gpu_ids.length, 1)" style="width: 100%" />
          </el-form-item>
          <el-form-item label="最大 Trial 数">
            <el-input-number v-model="planForm.max_trials" :min="1" style="width: 100%" />
          </el-form-item>
          <el-form-item label="最大搜索时长(分钟)">
            <el-input-number v-model="planForm.max_duration_minutes" :min="1" style="width: 100%" />
          </el-form-item>
        </div>

        <el-form-item label="基础训练参数">
          <div class="param-grid">
            <div v-for="field in BASIC_FIELD_DEFS" :key="field.key" class="param-card">
              <label class="param-card__label">{{ field.label }}</label>
              <el-input-number
                v-model="planForm.config[field.key]"
                :min="field.min"
                :step="field.step || 1"
                style="width: 100%"
              />
              <div class="param-card__hint">{{ field.hint }}</div>
            </div>
          </div>
        </el-form-item>

        <el-alert
          title="已启用显存保护：训练进程因 CUDA OOM 失败时，会自动先降低 batch，再降低 imgsz 重试；Ultralytics 已自行处理的 CPU fallback 警告不会触发重训。"
          type="info"
          show-icon
          :closable="false"
          class="mb-16"
        />

        <div class="dino-strategy-card">
          <div class="dino-strategy-card__header">
            <div>
              <strong>DINO 数据策略</strong>
              <div class="hint-text">训练前离线理解数据集，生成 cluster 与采样权重；不进入推理链路，不修改 YOLO forward。</div>
            </div>
            <el-switch
              v-model="planForm.data_strategy.enabled"
              inline-prompt
              active-text="启用"
              inactive-text="关闭"
            />
          </div>
          <div class="dino-strategy-card__signal">
            <span>离线特征</span>
            <span>KMeans 聚类</span>
            <span>Weighted Sampler</span>
            <span>蒸馏建议</span>
          </div>
          <div v-if="planForm.data_strategy.enabled" class="dino-config-grid">
            <el-form-item label="特征提取器">
              <el-select v-model="planForm.data_strategy.extractor" style="width: 100%">
                <el-option v-for="option in DINO_EXTRACTOR_OPTIONS" :key="option.value" :label="option.label" :value="option.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="聚类数量">
              <el-input-number v-model="planForm.data_strategy.n_clusters" :min="1" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="DINO Batch">
              <el-input-number v-model="planForm.data_strategy.batch_size" :min="1" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="默认采样权重">
              <el-input-number v-model="planForm.data_strategy.default_weight" :min="0.1" :step="0.1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="设备">
              <el-select v-model="planForm.data_strategy.device" style="width: 100%">
                <el-option label="自动(auto)" value="auto" />
                <el-option label="CPU" value="cpu" />
                <el-option label="CUDA" value="cuda" />
              </el-select>
            </el-form-item>
            <el-form-item label="随机种子">
              <el-input-number v-model="planForm.data_strategy.seed" :min="0" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="缓存策略">
              <el-switch v-model="planForm.data_strategy.force" inline-prompt active-text="重算" inactive-text="复用" />
            </el-form-item>
          </div>
          <el-alert
            v-if="planForm.data_strategy.enabled"
            :title="planForm.data_strategy.extractor === 'mock' ? '当前使用 mock extractor，可直接验证完整流程；真实 DINOv3 需要训练容器能加载对应权重。' : '真实 DINOv3 会在训练前加载模型提取特征，若权重不可用会明确失败。'"
            type="warning"
            show-icon
            :closable="false"
            class="dino-strategy-card__alert"
          />
        </div>

        <div v-if="isYolo26" class="advanced-box">
          <div class="advanced-head">
            <div>
              <strong>YOLO26 参数模式</strong>
              <div class="hint-text">基础模式仅展示 epochs / imgsz / batch，高级参数按需展开修改。</div>
            </div>
            <el-button @click="advancedDialogVisible = true">
              {{ advancedEnabled ? `高级参数已启用 ${advancedOverrideCount} 项` : '打开高级参数' }}
            </el-button>
          </div>
        </div>

        <div v-if="planForm.strategy !== 'single'" class="search-box">
          <div class="search-header">
            <div>
              <strong>搜索空间</strong>
              <div class="hint-text">网格搜索使用候选值列表；随机/贝叶斯使用类型与范围。</div>
            </div>
            <el-button type="primary" plain @click="addSearchRow">新增参数</el-button>
          </div>

          <div v-if="searchRows.length === 0" class="hint-text">当前未配置搜索空间。</div>
          <div v-for="row in searchRows" :key="row.id" class="search-row">
            <el-select v-model="row.key" placeholder="参数" class="search-cell">
              <el-option v-for="option in searchParameterOptions" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>

            <template v-if="planForm.strategy === 'grid_search'">
              <el-input v-model="row.valuesText" placeholder="候选值，逗号分隔" class="search-cell search-cell-wide" />
            </template>

            <template v-else>
              <el-select v-model="row.type" class="search-cell">
                <el-option label="离散枚举" value="categorical" />
                <el-option label="整数区间" value="int" />
                <el-option label="浮点区间" value="float" />
              </el-select>
              <el-input v-if="row.type === 'categorical'" v-model="row.valuesText" placeholder="候选值，逗号分隔" class="search-cell search-cell-wide" />
              <template v-else>
                <el-input-number v-model="row.min" :step="row.type === 'float' ? 0.0001 : 1" class="search-cell" />
                <el-input-number v-model="row.max" :step="row.type === 'float' ? 0.0001 : 1" class="search-cell" />
                <el-input-number v-model="row.step" :min="row.type === 'int' ? 1 : undefined" :step="row.type === 'float' ? 0.0001 : 1" class="search-cell" />
                <el-checkbox v-if="row.type === 'float'" v-model="row.log">对数采样</el-checkbox>
              </template>
            </template>

            <el-button text type="danger" @click="removeSearchRow(row.id)">删除</el-button>
          </div>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="createPlan">创建</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="advancedDialogVisible" title="YOLO26 高级参数" width="760px" append-to-body>
      <div class="advanced-grid">
        <div v-for="field in ADVANCED_FIELD_DEFS" :key="field.key" class="advanced-item">
          <label>{{ field.label }}</label>
          <el-switch v-if="field.type === 'bool'" v-model="advancedConfig[field.key]" />
          <el-select v-else-if="field.type === 'select'" v-model="advancedConfig[field.key]" style="width: 100%">
            <el-option v-for="option in field.options" :key="String(option)" :label="String(option)" :value="option" />
          </el-select>
          <el-input-number
            v-else
            v-model="advancedConfig[field.key]"
            :step="field.step || 1"
            :min="field.min"
            :max="field.max"
            style="width: 100%"
          />
        </div>
      </div>
      <template #footer>
        <el-button @click="resetAdvancedConfig">恢复默认</el-button>
        <el-button @click="advancedDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="projectAutoTuneDialogVisible" title="任务级持续 AI 自动调优设置" width="860px" append-to-body>
      <el-alert
        title="普通训练调优和蒸馏任务调优并存；同一训练任务同一时间仍串行生成 1 个自动优化计划，避免抢占资源。"
        type="info"
        :closable="false"
        show-icon
        class="mb-16"
      />
      <el-form label-position="top">
        <el-tabs v-model="projectAutoTuneDialogChannel" class="auto-tune-settings-tabs">
          <el-tab-pane label="普通训练调优" name="standard">
            <div class="form-grid">
              <el-form-item label="目标指标">
                <el-input model-value="mAP50" disabled />
              </el-form-item>
              <el-form-item label="数据集策略">
                <el-select v-model="projectAutoTuneForm.standard.dataset_policy" style="width: 100%">
                  <el-option label="自动切到项目最新数据集版本" value="latest" />
                  <el-option label="锁定当前基线数据集版本" value="baseline" />
                </el-select>
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="最大轮数">
                <el-input-number v-model="projectAutoTuneForm.standard.max_rounds" :min="1" :max="200" style="width: 100%" />
              </el-form-item>
              <el-form-item label="最大预算时长(分钟)">
                <el-input-number v-model="projectAutoTuneForm.standard.max_budget_minutes" :min="1" style="width: 100%" />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="连续无提升停止轮数">
                <el-input-number v-model="projectAutoTuneForm.standard.no_improve_rounds" :min="1" :max="50" style="width: 100%" />
              </el-form-item>
              <el-form-item label="最小提升阈值">
                <el-input-number v-model="projectAutoTuneForm.standard.improvement_threshold" :min="0" :step="0.001" :precision="3" style="width: 100%" />
              </el-form-item>
            </div>
          </el-tab-pane>
          <el-tab-pane label="蒸馏任务调优" name="distill">
            <div class="form-grid">
              <el-form-item label="目标指标">
                <el-input model-value="mAP50" disabled />
              </el-form-item>
              <el-form-item label="数据集策略">
                <el-select v-model="projectAutoTuneForm.distill.dataset_policy" style="width: 100%">
                  <el-option label="自动切到项目最新数据集版本" value="latest" />
                  <el-option label="锁定当前基线数据集版本" value="baseline" />
                </el-select>
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="Teacher 来源">
                <el-select v-model="projectAutoTuneForm.distill.teacher_source_type" style="width: 100%">
                  <el-option label="项目最佳 Trial" value="project_best" />
                  <el-option label="指定 Trial 产物" value="trial_artifact" />
                  <el-option label="指定基础模型" value="base_model" />
                </el-select>
              </el-form-item>
              <el-form-item v-if="projectAutoTuneForm.distill.teacher_source_type === 'trial_artifact'" label="Teacher Trial">
                <el-select v-model="projectAutoTuneForm.distill.teacher_trial_id" filterable clearable style="width: 100%">
                  <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
                </el-select>
              </el-form-item>
              <el-form-item v-else-if="projectAutoTuneForm.distill.teacher_source_type === 'base_model'" label="Teacher 基础模型">
                <el-select v-model="projectAutoTuneForm.distill.teacher_base_model_id" filterable clearable style="width: 100%">
                  <el-option v-for="model in baseModels" :key="model.id" :label="model.display_name || model.name" :value="model.id" />
                </el-select>
              </el-form-item>
              <el-form-item v-else label="Teacher 策略">
                <el-input model-value="启动蒸馏计划时自动解析项目最佳 Trial" disabled />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="最大轮数">
                <el-input-number v-model="projectAutoTuneForm.distill.max_rounds" :min="1" :max="200" style="width: 100%" />
              </el-form-item>
              <el-form-item label="连续无提升停止轮数">
                <el-input-number v-model="projectAutoTuneForm.distill.no_improve_rounds" :min="1" :max="50" style="width: 100%" />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="蒸馏总权重">
                <el-input-number v-model="projectAutoTuneForm.distill.distill_config.distill_loss_weight" :min="0" :step="0.05" :precision="3" style="width: 100%" />
              </el-form-item>
              <el-form-item label="logits 权重">
                <el-input-number v-model="projectAutoTuneForm.distill.distill_config.logits_weight" :min="0" :step="0.05" :precision="3" style="width: 100%" />
              </el-form-item>
            </div>
            <div class="form-grid">
              <el-form-item label="feature 权重">
                <el-input-number v-model="projectAutoTuneForm.distill.distill_config.feature_weight" :min="0" :step="0.05" :precision="3" style="width: 100%" />
              </el-form-item>
              <el-form-item label="temperature">
                <el-input-number v-model="projectAutoTuneForm.distill.distill_config.temperature" :min="0.1" :step="0.1" :precision="2" style="width: 100%" />
              </el-form-item>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-form>
      <template #footer>
        <el-button @click="projectAutoTuneDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="projectAutoTuneSaving" @click="saveProjectAutoTune">保存配置</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="planConfigDialogVisible" :title="planConfigDialogTitle" width="880px" append-to-body>
      <el-alert
        :title="planConfigEditable ? '当前计划可修改训练参数' : '当前状态仅支持查看配置'"
        :description="planConfigEditable ? '保存后仅影响后续启动或重试，不会修改历史 Trial 配置。' : '运行中或已完成计划不允许修改，当前窗口为只读。'"
        :type="planConfigEditable ? 'info' : 'warning'"
        :closable="false"
        class="mb-16"
        show-icon
      />

      <div class="config-meta" v-if="planConfigForm.id !== null">
        <el-tag effect="plain">状态: {{ planConfigForm.status || '-' }}</el-tag>
        <el-tag effect="plain">模式: {{ strategyLabel(planConfigForm.strategy) }}</el-tag>
        <el-tag effect="plain">训练类型: {{ trainingModeLabel(planConfigForm.training_mode) }}</el-tag>
        <el-tag effect="plain">模型: {{ planConfigSelectedModel?.display_name || '-' }}</el-tag>
      </div>

      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="训练类型">
            <el-input :model-value="trainingModeLabel(planConfigForm.training_mode)" disabled />
          </el-form-item>
          <el-form-item label="初始化来源">
            <el-input :model-value="planConfigForm.init_source_type === 'trial_artifact' ? '历史 Trial best.pt' : '基础模型'" disabled />
          </el-form-item>
        </div>

        <div v-if="planConfigForm.training_mode === 'finetune'" class="form-grid">
          <el-form-item label="初始化 Trial">
            <el-select v-model="planConfigForm.init_source_trial_id" :disabled="!planConfigEditable || planConfigForm.init_source_type !== 'trial_artifact'" filterable style="width: 100%">
              <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="冻结策略">
            <el-select v-model="planConfigForm.freeze_mode" :disabled="!planConfigEditable" style="width: 100%">
              <el-option v-for="option in FREEZE_MODE_OPTIONS" :key="option.value" :label="option.label" :value="option.value" />
            </el-select>
          </el-form-item>
        </div>

        <el-form-item v-if="planConfigForm.training_mode === 'finetune' && planConfigForm.freeze_mode === 'custom'" label="自定义冻结层">
          <el-input v-model="planConfigForm.freeze_layers_text" :disabled="!planConfigEditable" placeholder="输入层索引，逗号分隔，例如 0,1,2,3" />
        </el-form-item>

        <div v-if="planConfigForm.training_mode === 'distill'" class="form-grid">
          <el-form-item label="Teacher 来源">
            <el-select v-model="planConfigForm.teacher_source_type" :disabled="!planConfigEditable" style="width: 100%">
              <el-option label="项目最佳 Trial" value="project_best" />
              <el-option label="历史 Trial" value="trial_artifact" />
              <el-option label="基础模型" value="base_model" />
            </el-select>
          </el-form-item>
          <el-form-item label="Student 初始化来源">
            <el-select v-model="planConfigForm.init_source_type" :disabled="!planConfigEditable" style="width: 100%">
              <el-option label="基础模型" value="base_model" />
              <el-option label="历史 Trial best.pt" value="trial_artifact" />
            </el-select>
          </el-form-item>
        </div>

        <div v-if="planConfigForm.training_mode === 'distill'" class="form-grid">
          <el-form-item v-if="planConfigForm.teacher_source_type === 'trial_artifact'" label="Teacher Trial">
            <el-select v-model="planConfigForm.teacher_trial_id" :disabled="!planConfigEditable" filterable style="width: 100%">
              <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
            </el-select>
          </el-form-item>
          <el-form-item v-else-if="planConfigForm.teacher_source_type === 'base_model'" label="Teacher 基础模型">
            <el-select v-model="planConfigForm.teacher_base_model_id" :disabled="!planConfigEditable" style="width: 100%">
              <el-option v-for="model in baseModels.filter((item) => item.architecture === 'yolo26')" :key="model.id" :label="model.display_name" :value="model.id" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="planConfigForm.init_source_type === 'trial_artifact'" label="Student 初始化 Trial">
            <el-select v-model="planConfigForm.init_source_trial_id" :disabled="!planConfigEditable" filterable style="width: 100%">
              <el-option v-for="trial in completedProjectTrials" :key="trial.id" :label="formatTrialOptionLabel(trial)" :value="trial.id" />
            </el-select>
          </el-form-item>
        </div>

        <div v-if="planConfigForm.training_mode === 'distill'" class="distill-flow-card">
          <div class="distill-flow-card__header">
            <div>
              <strong>当前蒸馏链路</strong>
              <div class="hint-text">展示该计划实际表达的 teacher、student 和数据集。</div>
            </div>
            <el-tag type="warning" effect="light">Teacher -> Student</el-tag>
          </div>
          <div class="distill-flow">
            <div class="distill-flow__node">
              <span>Teacher</span>
              <strong>{{ planConfigTeacherLabel }}</strong>
              <small>{{ planConfigForm.teacher_source_type === 'project_best' ? '启动时动态选择项目最佳' : '按当前配置固定来源' }}</small>
            </div>
            <div class="distill-flow__arrow">蒸馏到</div>
            <div class="distill-flow__node">
              <span>Student</span>
              <strong>{{ planConfigStudentLabel }}</strong>
              <small>{{ planConfigStudentInitHint }}</small>
            </div>
            <div class="distill-flow__node distill-flow__node--dataset">
              <span>训练数据</span>
              <strong>{{ planConfigDatasetLabel }}</strong>
              <small>计划绑定的数据集版本</small>
            </div>
          </div>
        </div>

        <div v-if="planConfigForm.training_mode === 'distill'" class="form-grid">
          <el-form-item label="蒸馏损失权重">
            <el-input-number v-model="planConfigForm.distill_config.distill_loss_weight" :disabled="!planConfigEditable" :min="0" :step="0.1" style="width: 100%" />
          </el-form-item>
          <el-form-item label="Temperature">
            <el-input-number v-model="planConfigForm.distill_config.temperature" :disabled="!planConfigEditable" :min="0.1" :step="0.1" style="width: 100%" />
          </el-form-item>
        </div>

        <el-form-item label="基础训练参数">
          <div class="param-grid">
            <div v-for="field in BASIC_FIELD_DEFS" :key="field.key" class="param-card">
              <label class="param-card__label">{{ field.label }}</label>
              <el-input-number
                v-model="planConfigForm.config[field.key]"
                :min="field.min"
                :step="field.step || 1"
                :disabled="!planConfigEditable"
                style="width: 100%"
              />
              <div class="param-card__hint">{{ field.hint }}</div>
            </div>
          </div>
        </el-form-item>

        <el-alert
          title="当前计划默认开启显存保护：训练进程因 OOM 失败时会自动降 batch / imgsz 自恢复；CPU fallback 警告不会触发重训。"
          type="info"
          show-icon
          :closable="false"
          class="mb-16"
        />

        <div class="dino-strategy-card">
          <div class="dino-strategy-card__header">
            <div>
              <strong>DINO 数据策略</strong>
              <div class="hint-text">仅影响后续启动或重试的训练采样；不会改变历史 Trial，也不会进入推理。</div>
            </div>
            <el-switch
              v-model="planConfigForm.data_strategy.enabled"
              :disabled="!planConfigEditable"
              inline-prompt
              active-text="启用"
              inactive-text="关闭"
            />
          </div>
          <div v-if="planConfigForm.data_strategy.enabled" class="dino-config-grid">
            <el-form-item label="特征提取器">
              <el-select v-model="planConfigForm.data_strategy.extractor" :disabled="!planConfigEditable" style="width: 100%">
                <el-option v-for="option in DINO_EXTRACTOR_OPTIONS" :key="option.value" :label="option.label" :value="option.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="聚类数量">
              <el-input-number v-model="planConfigForm.data_strategy.n_clusters" :disabled="!planConfigEditable" :min="1" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="DINO Batch">
              <el-input-number v-model="planConfigForm.data_strategy.batch_size" :disabled="!planConfigEditable" :min="1" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="默认采样权重">
              <el-input-number v-model="planConfigForm.data_strategy.default_weight" :disabled="!planConfigEditable" :min="0.1" :step="0.1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="设备">
              <el-select v-model="planConfigForm.data_strategy.device" :disabled="!planConfigEditable" style="width: 100%">
                <el-option label="自动(auto)" value="auto" />
                <el-option label="CPU" value="cpu" />
                <el-option label="CUDA" value="cuda" />
              </el-select>
            </el-form-item>
            <el-form-item label="随机种子">
              <el-input-number v-model="planConfigForm.data_strategy.seed" :disabled="!planConfigEditable" :min="0" :step="1" style="width: 100%" />
            </el-form-item>
            <el-form-item label="缓存策略">
              <el-switch v-model="planConfigForm.data_strategy.force" :disabled="!planConfigEditable" inline-prompt active-text="重算" inactive-text="复用" />
            </el-form-item>
          </div>
          <div v-if="planConfigForm.data_strategy.enabled" class="dino-strategy-card__signal">
            <span>{{ planConfigForm.data_strategy.extractor === 'mock' ? 'mock 验证模式' : '真实 DINOv3' }}</span>
            <span>{{ planConfigForm.data_strategy.n_clusters }} clusters</span>
            <span>默认权重 {{ planConfigForm.data_strategy.default_weight }}</span>
            <span>单卡采样生效</span>
          </div>
        </div>

        <div v-if="planConfigIsYolo26" class="advanced-box">
          <div class="advanced-head">
            <div>
              <strong>YOLO26 高级参数</strong>
              <div class="hint-text">
                {{ planConfigAdvancedEnabled ? `已启用高级参数覆盖 ${planConfigAdvancedOverrideCount} 项` : '当前仅使用基础参数，高级参数保持默认值。' }}
              </div>
            </div>
            <div class="advanced-actions">
              <el-switch
                v-model="planConfigAdvancedEnabled"
                :disabled="!planConfigEditable"
                inline-prompt
                active-text="启用覆盖"
                inactive-text="默认"
              />
              <el-button @click="planConfigAdvancedDialogVisible = true">
                {{ planConfigEditable ? '查看/编辑高级参数' : '查看高级参数' }}
              </el-button>
            </div>
          </div>
        </div>
      </el-form>

      <template #footer>
        <el-button @click="planConfigDialogVisible = false">关闭</el-button>
        <el-button
          v-if="planConfigEditable"
          type="primary"
          :loading="planConfigSubmitting"
          @click="savePlanConfig"
        >
          保存配置
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="planConfigAdvancedDialogVisible"
      :title="planConfigEditable ? '训练计划高级参数' : '训练计划高级参数（只读）'"
      width="760px"
      append-to-body
    >
      <div class="hint-text mb-16">
        {{ planConfigAdvancedEnabled ? '当前已启用高级参数覆盖，保存计划后将用于后续启动或重试。' : '当前未启用高级参数覆盖，可仅查看默认值。' }}
      </div>
      <div class="advanced-grid">
        <div v-for="field in ADVANCED_FIELD_DEFS" :key="field.key" class="advanced-item">
          <label>{{ field.label }}</label>
          <el-switch
            v-if="field.type === 'bool'"
            v-model="planConfigAdvancedConfig[field.key]"
            :disabled="!planConfigEditable || !planConfigAdvancedEnabled"
          />
          <el-select
            v-else-if="field.type === 'select'"
            v-model="planConfigAdvancedConfig[field.key]"
            :disabled="!planConfigEditable || !planConfigAdvancedEnabled"
            style="width: 100%"
          >
            <el-option v-for="option in field.options" :key="String(option)" :label="String(option)" :value="option" />
          </el-select>
          <el-input-number
            v-else
            v-model="planConfigAdvancedConfig[field.key]"
            :step="field.step || 1"
            :min="field.min"
            :max="field.max"
            :disabled="!planConfigEditable || !planConfigAdvancedEnabled"
            style="width: 100%"
          />
        </div>
      </div>
      <template #footer>
        <el-button :disabled="!planConfigEditable || !planConfigAdvancedEnabled" @click="resetPlanConfigAdvancedConfig">恢复默认</el-button>
        <el-button @click="planConfigAdvancedDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-drawer v-model="logDrawerVisible" title="Trial 日志" size="50%">
      <div class="log-meta">
        <el-tag :type="activeLogTrialStatus === 'running' ? 'success' : 'info'">{{ activeLogTrialStatus || 'unknown' }}</el-tag>
        <el-tag v-if="activeLogTrial?.oom_retry_count" :type="getTrialOomTagType(activeLogTrial)" effect="plain">
          {{ getTrialOomLabel(activeLogTrial) }}
        </el-tag>
        <span>{{ activeLogUpdatedAt ? `更新时间 ${formatDateTime(activeLogUpdatedAt)}` : '等待日志输出' }}</span>
        <span v-if="activeLogTrial?.oom_last_reason" class="hint-text">
          {{ activeLogTrial.oom_last_reason }}
        </span>
        <span v-if="activeLogTruncated" class="hint-text">
          {{ logHintText }}
        </span>
      </div>
      <div v-if="showActiveLogProgress" class="log-progress-panel">
        <div class="log-progress-panel__header">
          <strong>{{ activeLogProgressMessage || '训练进度' }}</strong>
          <span>{{ activeLogProgressPercent }}%</span>
        </div>
        <el-progress
          :percentage="activeLogProgressPercent"
          :status="activeLogTrialStatus === 'completed' ? 'success' : activeLogTrialStatus === 'failed' ? 'exception' : undefined"
          :stroke-width="10"
        />
        <div v-if="activeLogMetricItems.length" class="log-progress-panel__metrics">
          <div v-for="item in activeLogMetricItems" :key="item.key">
            <span>{{ item.label }}</span>
            <strong>{{ item.value }}</strong>
          </div>
        </div>
      </div>
      <pre class="log-output">{{ currentLog }}</pre>
    </el-drawer>

    <el-dialog v-model="analysisDialogVisible" title="AI 调参建议" width="860px" append-to-body>
      <div v-if="analysisTrial" class="analysis-meta">
        <el-tag effect="plain">Trial {{ analysisTrial.exp_no }}</el-tag>
        <el-tag effect="plain">状态: {{ analysisStatusLabel }}</el-tag>
        <el-tag v-if="analysisData?.model" effect="plain">模型: {{ analysisData.model }}</el-tag>
        <el-tag v-if="analysisData?.confidence" effect="plain">置信度: {{ analysisData.confidence }}</el-tag>
      </div>

      <el-alert
        v-if="analysisAlertText"
        :title="analysisAlertText"
        :type="analysisAlertType"
        :closable="false"
        class="mb-16"
        show-icon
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
            <h4>参数对比</h4>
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
                :key="String(key)"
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

      <template #footer>
        <el-button
          type="primary"
          plain
          :disabled="!canStartHybridOptimization"
          @click="showHybridPreview"
        >
          启动混合优化搜索
        </el-button>
        <el-button @click="analysisDialogVisible = false">关闭</el-button>
        <el-button
          type="primary"
          :loading="analysisSubmitting"
          :disabled="!analysisTrial || !canRequestAnalysis"
          @click="requestAnalysis"
        >
          {{ analysisData?.status && analysisData.status !== 'not_started' ? '重新分析' : '生成建议' }}
        </el-button>
      </template>
    </el-dialog>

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

    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import StatusTag from '@/components/common/StatusTag.vue'
import { formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'
import { buildProjectTrainingCenterLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute, resolveTaskIdFromRoute } from '@/utils/projectRoutes'

const REFRESH_INTERVAL_MS = 5000
const LOG_TAIL_BYTES = 256 * 1024
const LOG_TAIL_LINES = 2000
const BASIC_PARAMS = ['epochs', 'imgsz', 'batch']
const RESERVED_TRAINING_CONFIG_KEYS = [...BASIC_PARAMS, 'oom_policy', 'data_strategy']
const EDITABLE_PLAN_STATUSES = ['draft', 'paused', 'failed']
const RUNNING_TRIAL_STATUSES = ['created', 'queued', 'preparing', 'ready', 'training', 'running', 'exporting', 'benchmarking', 'reporting']
const TERMINAL_TRIAL_STATUSES = ['completed', 'failed', 'cancelled', 'stopped']
const TRAINING_PLAN_PAGE_SIZE_OPTIONS = [
  { label: '全部', value: 'all' },
  { label: '10条/页', value: 10 },
  { label: '20条/页', value: 20 },
] as const
const TRAINING_MODE_OPTIONS = [
  { label: '普通训练', value: 'standard' },
  { label: '微调', value: 'finetune' },
  { label: '蒸馏', value: 'distill' },
] as const
const FREEZE_MODE_OPTIONS = [
  { label: '不冻结', value: 'none' },
  { label: '冻结前半层(backbone)', value: 'backbone' },
  { label: '冻结检测头(head)', value: 'head' },
  { label: '自定义层索引', value: 'custom' },
] as const
const BASIC_FIELD_DEFS = [
  { key: 'epochs', label: '训练轮数', hint: '完整遍历数据集的次数，越大训练越久。', min: 1, step: 1 },
  { key: 'imgsz', label: '图像尺寸', hint: '输入分辨率，越大通常精度更高但更占显存。', min: 64, step: 32 },
  { key: 'batch', label: 'Batch Size', hint: '每次迭代的图片数，越大吞吐越高但更占显存。', min: 1, step: 1 },
] as const

const ADVANCED_FIELD_DEFS = [
  { key: 'lr0', label: '初始学习率', type: 'float', step: 0.0001, min: 0 },
  { key: 'lrf', label: '最终学习率系数', type: 'float', step: 0.0001, min: 0 },
  { key: 'momentum', label: '动量', type: 'float', step: 0.001, min: 0 },
  { key: 'weight_decay', label: '权重衰减', type: 'float', step: 0.0001, min: 0 },
  { key: 'warmup_epochs', label: '预热轮数', type: 'float', step: 0.1, min: 0 },
  { key: 'warmup_momentum', label: '预热动量', type: 'float', step: 0.01, min: 0 },
  { key: 'warmup_bias_lr', label: '预热偏置学习率', type: 'float', step: 0.01, min: 0 },
  { key: 'box', label: 'Box Loss', type: 'float', step: 0.1, min: 0 },
  { key: 'cls', label: 'Cls Loss', type: 'float', step: 0.1, min: 0 },
  { key: 'dfl', label: 'DFL Loss', type: 'float', step: 0.1, min: 0 },
  { key: 'pose', label: 'Pose Loss', type: 'float', step: 0.1, min: 0 },
  { key: 'kobj', label: 'Kobj Loss', type: 'float', step: 0.1, min: 0 },
  { key: 'label_smoothing', label: '标签平滑', type: 'float', step: 0.01, min: 0 },
  { key: 'nbs', label: 'NBS', type: 'int', step: 1, min: 1 },
  { key: 'hsv_h', label: 'HSV-H', type: 'float', step: 0.001, min: 0 },
  { key: 'hsv_s', label: 'HSV-S', type: 'float', step: 0.01, min: 0 },
  { key: 'hsv_v', label: 'HSV-V', type: 'float', step: 0.01, min: 0 },
  { key: 'degrees', label: '旋转', type: 'float', step: 0.1, min: 0 },
  { key: 'translate', label: '平移', type: 'float', step: 0.01, min: 0 },
  { key: 'scale', label: '缩放', type: 'float', step: 0.01, min: 0 },
  { key: 'shear', label: '剪切', type: 'float', step: 0.1, min: 0 },
  { key: 'perspective', label: '透视', type: 'float', step: 0.0001, min: 0 },
  { key: 'flipud', label: '上下翻转', type: 'float', step: 0.01, min: 0 },
  { key: 'fliplr', label: '左右翻转', type: 'float', step: 0.01, min: 0 },
  { key: 'mosaic', label: 'Mosaic', type: 'float', step: 0.01, min: 0 },
  { key: 'mixup', label: 'Mixup', type: 'float', step: 0.01, min: 0 },
  { key: 'copy_paste', label: 'Copy Paste', type: 'float', step: 0.01, min: 0 },
  { key: 'patience', label: '早停 Patience', type: 'int', step: 1, min: 1 },
  { key: 'optimizer', label: '优化器', type: 'select', options: ['auto', 'SGD', 'Adam', 'AdamW', 'RMSProp'] },
  { key: 'seed', label: '随机种子', type: 'int', step: 1, min: 0 },
  { key: 'cache', label: 'Cache', type: 'bool' },
  { key: 'workers', label: 'Workers', type: 'int', step: 1, min: 1 },
  { key: 'pretrained', label: 'Pretrained', type: 'bool' },
  { key: 'amp', label: 'AMP', type: 'bool' },
  { key: 'fraction', label: '训练数据比例', type: 'float', step: 0.01, min: 0.01, max: 1 },
  { key: 'close_mosaic', label: '关闭 Mosaic 轮数', type: 'int', step: 1, min: 0 },
]

const ADVANCED_DEFAULTS = Object.freeze({
  lr0: 0.01,
  lrf: 0.01,
  momentum: 0.937,
  weight_decay: 0.0005,
  warmup_epochs: 3.0,
  warmup_momentum: 0.8,
  warmup_bias_lr: 0.1,
  box: 7.5,
  cls: 0.5,
  dfl: 1.5,
  pose: 12.0,
  kobj: 2.0,
  label_smoothing: 0.0,
  nbs: 64,
  hsv_h: 0.015,
  hsv_s: 0.7,
  hsv_v: 0.4,
  degrees: 0.0,
  translate: 0.1,
  scale: 0.5,
  shear: 0.0,
  perspective: 0.0,
  flipud: 0.0,
  fliplr: 0.5,
  mosaic: 1.0,
  mixup: 0.0,
  copy_paste: 0.0,
  patience: 50,
  optimizer: 'auto',
  seed: 42,
  cache: false,
  workers: 2,
  pretrained: true,
  amp: true,
  fraction: 1.0,
  close_mosaic: 10,
})
const DISTILL_DEFAULTS = Object.freeze({
  enabled: true,
  distill_loss_weight: 0.5,
  logits_weight: 1.0,
  feature_weight: 0.0,
  temperature: 1.0,
})
const DEFAULT_OOM_POLICY = Object.freeze({
  enabled: true,
  max_retries: 3,
  batch_reduce_factor: 0.5,
  min_batch: 1,
  imgsz_reduce_step: 128,
  min_imgsz: 320,
  treat_cpu_fallback_as_oom: false,
})
const DINO_EXTRACTOR_OPTIONS = [
  { label: 'Mock extractor（推荐先验证）', value: 'mock' },
  { label: '真实 DINOv3', value: 'dino' },
] as const
const DINO_STRATEGY_DEFAULTS = Object.freeze({
  enabled: false,
  type: 'dino_weighted_sampling',
  extractor: 'mock',
  n_clusters: 20,
  default_weight: 1.0,
  device: 'auto',
  batch_size: 32,
  seed: 42,
  force: false,
})
type AutoTuneChannel = 'standard' | 'distill'
const AUTO_TUNE_CHANNEL_META = [
  {
    key: 'standard' as AutoTuneChannel,
    title: '普通训练自动调优',
    badge: 'Standard',
    tagType: 'success',
    description: '只调优 YOLO 常规训练参数，生成普通训练计划。',
  },
  {
    key: 'distill' as AutoTuneChannel,
    title: '蒸馏任务自动调优',
    badge: 'Distill',
    tagType: 'warning',
    description: '复用现有蒸馏模块，调优常规参数和蒸馏权重。',
  },
] as const
const AUTO_TUNE_DEFAULT_CHANNEL_CONFIG = Object.freeze({
  enabled: false,
  target_metric: 'map50',
  max_rounds: 10,
  max_budget_minutes: 1440,
  no_improve_rounds: 3,
  improvement_threshold: 0.001,
  dataset_policy: 'latest',
})
const AUTO_TUNE_DEFAULT_STATE = Object.freeze({
  status: 'idle',
  round: 0,
  last_reason: '',
  best_map50: null,
  no_improve_rounds_count: 0,
  latest_generated_plan_id: null,
  baseline_plan_id: null,
  baseline_trial_id: null,
  latest_dataset_version_id: null,
  latest_decision: null,
})

const loading = ref(false)
const trainingCenterLoading = ref(false)
const trialsLoading = ref(false)
const taskLeaderboardLoading = ref(false)
const projectAutoTuneLoading = ref(false)
const projectAutoTuneSaving = ref(false)
const projectAutoTuneRunningChannel = ref<AutoTuneChannel | ''>('')
const projectAutoTuneSwitchingChannel = ref<AutoTuneChannel | ''>('')
const submitting = ref(false)
const taskSubmitting = ref(false)
const dialogVisible = ref(false)
const taskDialogVisible = ref(false)
const advancedDialogVisible = ref(false)
const projectAutoTuneDialogVisible = ref(false)
const projectAutoTuneDialogChannel = ref<AutoTuneChannel>('standard')
const planConfigDialogVisible = ref(false)
const planConfigAdvancedDialogVisible = ref(false)
const logDrawerVisible = ref(false)
const analysisDialogVisible = ref(false)
const autoRefresh = ref(true)
const plans = ref<any[]>([])
const trials = ref<any[]>([])
const projectTrials = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const taskLeaderboard = ref<any[]>([])
const projectAutoTune = ref<any | null>(null)
const projects = ref<any[]>([])
const baseModels = ref<any[]>([])
const datasetVersions = ref<any[]>([])
const datasets = ref<any[]>([])
const gpuOptions = ref<any[]>([])
const currentLog = ref('')
const analysisLoading = ref(false)
const analysisSubmitting = ref(false)
const analysisTrial = ref<any | null>(null)
const analysisData = ref<any | null>(null)
const hybridPreviewDialogVisible = ref(false)
const hybridPreviewLoading = ref(false)
const hybridSubmitting = ref(false)
const hybridPreviewData = ref<any | null>(null)
const currentLogTrialId = ref<number | null>(null)
const activeLogTrialStatus = ref('')
const activeLogUpdatedAt = ref<string>('')
const activeLogTruncated = ref(false)
const activeLogFileSize = ref(0)
const activeLogProgress = ref<number | null>(null)
const activeLogProgressMessage = ref('')
const activeLogMetrics = ref<Record<string, any>>({})
const activePlanId = ref<number | null>(null)
const lastRefreshAt = ref<Date | null>(null)
const advancedEnabled = ref(false)
const planConfigSubmitting = ref(false)
const planConfigAdvancedEnabled = ref(false)
const searchRows = ref<any[]>([])
const currentProjectId = ref<number | null>(null)
const currentTaskId = ref<number | null>(null)
const trainingProjectKeyword = ref('')
const trainingProjectOverview = ref<any[]>([])
const taskDialogMode = ref<'create' | 'edit'>('create')
const trainingPlanPage = ref(1)
const trainingPlanPageSize = ref<number | 'all'>(10)
const deletingPlanId = ref<number | null>(null)
const deletingTrialId = ref<number | null>(null)
let refreshTimer: number | null = null
const route = useRoute()
const router = useRouter()

const planForm = reactive({
  project_id: undefined as number | undefined,
  task_id: undefined as number | undefined,
  name: '',
  dataset_version_id: undefined as number | undefined,
  base_model_id: undefined as number | undefined,
  training_mode: 'standard',
  strategy: 'single',
  gpu_ids: [] as number[],
  max_parallel_trials: 1,
  max_trials: undefined as number | undefined,
  max_duration_minutes: undefined as number | undefined,
  init_source_type: 'base_model',
  init_source_trial_id: undefined as number | undefined,
  teacher_source_type: 'project_best',
  teacher_base_model_id: undefined as number | undefined,
  teacher_trial_id: undefined as number | undefined,
  freeze_mode: 'none',
  freeze_layers_text: '',
  distill_config: {
    ...DISTILL_DEFAULTS,
  },
  oom_policy: {
    ...DEFAULT_OOM_POLICY,
  },
  data_strategy: {
    ...DINO_STRATEGY_DEFAULTS,
  },
  config: {
    epochs: 100,
    imgsz: 640,
    batch: 16,
  },
})

const taskForm = reactive({
  id: undefined as number | undefined,
  project_id: undefined as number | undefined,
  name: '',
  description: '',
  dataset_version_id: undefined as number | undefined,
  base_model_id: undefined as number | undefined,
})

const createAutoTuneChannelForm = (channel: AutoTuneChannel) => ({
  ...AUTO_TUNE_DEFAULT_CHANNEL_CONFIG,
  training_mode: channel,
  init_source_type: 'base_model',
  init_source_trial_id: undefined as number | undefined,
  teacher_source_type: 'project_best',
  teacher_base_model_id: undefined as number | undefined,
  teacher_trial_id: undefined as number | undefined,
  distill_config: {
    ...DISTILL_DEFAULTS,
  },
})
const projectAutoTuneForm = reactive({
  standard: createAutoTuneChannelForm('standard'),
  distill: createAutoTuneChannelForm('distill'),
})

const advancedConfig = reactive<Record<string, any>>({ ...ADVANCED_DEFAULTS })
const planConfigAdvancedConfig = reactive<Record<string, any>>({ ...ADVANCED_DEFAULTS })
const planConfigForm = reactive({
  id: null as number | null,
  name: '',
  status: '',
  training_mode: 'standard',
  strategy: 'single',
  dataset_version_id: undefined as number | undefined,
  base_model_id: undefined as number | undefined,
  init_source_type: 'base_model',
  init_source_trial_id: undefined as number | undefined,
  teacher_source_type: '' as string,
  teacher_base_model_id: undefined as number | undefined,
  teacher_trial_id: undefined as number | undefined,
  freeze_mode: 'none',
  freeze_layers_text: '',
  distill_config: {
    ...DISTILL_DEFAULTS,
  },
  oom_policy: {
    ...DEFAULT_OOM_POLICY,
  },
  data_strategy: {
    ...DINO_STRATEGY_DEFAULTS,
  },
  config: {
    epochs: 100,
    imgsz: 640,
    batch: 16,
  },
})

const refreshIntervalSec = Math.floor(REFRESH_INTERVAL_MS / 1000)
const pageTitle = computed(() => '训练中心')
const pageSubtitle = computed(() => '按训练项目分类管理任务、计划、Trial 和排行榜')
const pageDescription = computed(() => '先选择训练项目，再进入项目训练详情。这样训练任务、计划、Trial 和指标归属更清晰。')
const activePlan = computed(() => plans.value.find((plan) => plan.id === activePlanId.value) || null)
const currentProject = computed(() => projects.value.find((project) => project.id === currentProjectId.value) || null)
const currentTask = computed(() => trainingTasks.value.find((task) => task.id === currentTaskId.value) || null)
const projectSelectionLocked = computed(() => isProjectWorkspaceRoute(route) && Boolean(resolveProjectIdFromRoute(route)))
const filteredTrainingProjectOverview = computed(() => {
  const keyword = trainingProjectKeyword.value.trim().toLowerCase()
  if (!keyword) return trainingProjectOverview.value
  return trainingProjectOverview.value.filter((item) => String(item.project_name || '').toLowerCase().includes(keyword))
})
const getAutoTuneConfig = (channel: AutoTuneChannel) =>
  projectAutoTune.value?.config?.[channel] || AUTO_TUNE_DEFAULT_CHANNEL_CONFIG
const getAutoTuneState = (channel: AutoTuneChannel) =>
  projectAutoTune.value?.state?.[channel] || AUTO_TUNE_DEFAULT_STATE
const getAutoTuneDecision = (channel: AutoTuneChannel) => getAutoTuneState(channel)?.latest_decision || null
const autoTuneStatusLabel = (channel: AutoTuneChannel) => {
  const status = getAutoTuneState(channel)?.status || 'idle'
  return ({
    idle: '等待历史结果',
    running: '运行中',
    stopped: '已关闭',
    completed: '已停止',
    failed: '异常',
  } as Record<string, string>)[status] || status
}
const autoTuneStatusMessage = (channel: AutoTuneChannel) => {
  if (!projectAutoTune.value) return '当前任务尚未加载自动调优状态。'
  return getAutoTuneState(channel)?.last_reason || '任务级持续 AI 自动调优已就绪。'
}
const autoTuneAlertType = (channel: AutoTuneChannel) => {
  const status = getAutoTuneState(channel)?.status || 'idle'
  if (status === 'failed') return 'warning'
  if (status === 'stopped' || status === 'idle') return 'info'
  return 'success'
}
const selectedModel = computed(() => baseModels.value.find((model) => model.id === planForm.base_model_id) || null)
const isYolo26 = computed(() => selectedModel.value?.architecture === 'yolo26')
const currentTaskDataset = computed(() => datasetVersions.value.find((version) => version.id === currentTask.value?.dataset_version_id) || null)
const currentTaskBaseModel = computed(() => baseModels.value.find((model) => model.id === currentTask.value?.base_model_id) || null)
const currentTaskDatasetLabel = computed(() => currentTaskDataset.value ? `${currentTaskDataset.value.dataset_name} / ${currentTaskDataset.value.version}` : '-')
const currentTaskBaseModelLabel = computed(() => currentTaskBaseModel.value?.display_name || '-')
const planFormDatasetLabel = computed(() => formatDatasetVersionLabel(planForm.dataset_version_id))
const planFormTeacherLabel = computed(() => formatTeacherLabel({
  teacher_source_type: planForm.teacher_source_type,
  teacher_base_model_id: planForm.teacher_base_model_id,
  teacher_trial_id: planForm.teacher_trial_id,
}))
const planFormStudentLabel = computed(() => formatStudentLabel({
  base_model_id: planForm.base_model_id,
  init_source_type: planForm.init_source_type,
  init_source_trial_id: planForm.init_source_trial_id,
}))
const planFormStudentInitHint = computed(() => formatStudentInitHint({
  init_source_type: planForm.init_source_type,
  init_source_trial_id: planForm.init_source_trial_id,
}))
const planConfigDatasetLabel = computed(() => formatDatasetVersionLabel(planConfigForm.dataset_version_id))
const planConfigTeacherLabel = computed(() => formatTeacherLabel({
  teacher_source_type: planConfigForm.teacher_source_type,
  teacher_base_model_id: planConfigForm.teacher_base_model_id,
  teacher_trial_id: planConfigForm.teacher_trial_id,
}))
const planConfigStudentLabel = computed(() => formatStudentLabel({
  base_model_id: planConfigForm.base_model_id,
  init_source_type: planConfigForm.init_source_type,
  init_source_trial_id: planConfigForm.init_source_trial_id,
}))
const planConfigStudentInitHint = computed(() => formatStudentInitHint({
  init_source_type: planConfigForm.init_source_type,
  init_source_trial_id: planConfigForm.init_source_trial_id,
}))
const availableStrategyOptions = computed(() =>
  planForm.training_mode === 'standard'
    ? [
        { label: '单次训练', value: 'single' },
        { label: '网格搜索', value: 'grid_search' },
        { label: '随机搜索', value: 'random_search' },
        { label: '贝叶斯优化', value: 'bayes_search' },
        { label: 'GLM 引导 + 贝叶斯', value: 'glm_bayes_search' },
      ]
    : [{ label: '单次训练', value: 'single' }],
)
const completedProjectTrials = computed(() =>
  projectTrials.value.filter((trial) => trial.status === 'completed' || trial.live_status === 'completed'),
)
const trainingPlanPageSizeOptions = TRAINING_PLAN_PAGE_SIZE_OPTIONS.map((item) => ({ ...item }))
const currentTaskPlanIdSet = computed(() => new Set(plans.value.map((plan) => Number(plan.id))))
const currentTaskTrials = computed(() => {
  const planIds = currentTaskPlanIdSet.value
  return projectTrials.value.filter((trial) =>
    planIds.has(Number(trial.plan_id))
      || Boolean(currentTaskId.value && Number(trial.task_id) === Number(currentTaskId.value)),
  )
})
const trainingPlanRows = computed(() => {
  const trialRowsByPlan = new Map<number, any[]>()
  for (const trial of currentTaskTrials.value) {
    const planId = Number(trial.plan_id)
    if (!trialRowsByPlan.has(planId)) {
      trialRowsByPlan.set(planId, [])
    }
    trialRowsByPlan.get(planId)?.push(trial)
  }

  return plans.value.flatMap((plan) => {
    const planTrials = (trialRowsByPlan.get(Number(plan.id)) || [])
      .slice()
      .sort((left, right) => {
        const leftTime = Date.parse(left.created_at || left.started_at || '') || 0
        const rightTime = Date.parse(right.created_at || right.started_at || '') || 0
        return rightTime - leftTime || Number(right.id || 0) - Number(left.id || 0)
      })

    if (planTrials.length === 0) {
      return [{
        row_key: `plan-${plan.id}-empty`,
        plan,
        trial: null,
      }]
    }

    return planTrials.map((trial) => ({
      row_key: `plan-${plan.id}-trial-${trial.id}`,
      plan,
      trial,
    }))
  })
})
const paginatedTrainingPlanRows = computed(() => {
  if (trainingPlanPageSize.value === 'all') return trainingPlanRows.value
  const pageSize = Number(trainingPlanPageSize.value)
  const start = (trainingPlanPage.value - 1) * pageSize
  return trainingPlanRows.value.slice(start, start + pageSize)
})
const planConfigSelectedModel = computed(() => baseModels.value.find((model) => model.id === planConfigForm.base_model_id) || null)
const planConfigIsYolo26 = computed(() => planConfigSelectedModel.value?.architecture === 'yolo26')
const planConfigEditable = computed(() => EDITABLE_PLAN_STATUSES.includes(planConfigForm.status))
const planConfigDialogTitle = computed(() => planConfigForm.name ? `训练计划配置 · ${planConfigForm.name}` : '训练计划配置')
const activeLogTrial = computed(() =>
  projectTrials.value.find((trial) => Number(trial.id) === Number(currentLogTrialId.value))
    || trials.value.find((trial) => Number(trial.id) === Number(currentLogTrialId.value))
    || null,
)
const activeTrialCount = computed(() =>
  currentTaskTrials.value.filter((trial) => RUNNING_TRIAL_STATUSES.includes(getTrialStatus(trial))).length,
)
const activePlanProgress = computed(() => {
  if (!activePlan.value) return '-'
  return `${activePlan.value.completed_trials || 0}/${activePlan.value.total_trials || 0}`
})
const lastRefreshText = computed(() =>
  lastRefreshAt.value ? formatDateTime(lastRefreshAt.value.toISOString()) : '尚未刷新',
)
const logHintText = computed(() => {
  if (!activeLogTruncated.value) return ''
  const sizeMb = (activeLogFileSize.value / 1024 / 1024).toFixed(1)
  return `日志较大，当前仅显示最近 ${Math.round(LOG_TAIL_BYTES / 1024)}KB / ${LOG_TAIL_LINES} 行，总大小 ${sizeMb}MB`
})
const activeLogProgressPercent = computed(() => {
  if (typeof activeLogProgress.value !== 'number') return 0
  return Math.min(100, Math.max(0, Math.round(activeLogProgress.value * 100)))
})
const showActiveLogProgress = computed(() =>
  ['queued', 'preparing', 'ready', 'training', 'running', 'exporting', 'benchmarking', 'reporting', 'completed', 'failed'].includes(activeLogTrialStatus.value)
    && (activeLogProgressMessage.value || typeof activeLogProgress.value === 'number'),
)
const activeLogMetricItems = computed(() => {
  const metrics = activeLogMetrics.value || {}
  return [
    { key: 'map50', label: 'mAP50', value: formatMetric(metrics.map50) },
    { key: 'map50_95', label: 'mAP50-95', value: formatMetric(metrics.map50_95) },
    { key: 'precision', label: 'Precision', value: formatMetric(metrics.precision) },
    { key: 'recall', label: 'Recall', value: formatMetric(metrics.recall) },
  ].filter((item) => item.value !== '-')
})

const mergeListByKey = <T extends Record<string, any>>(
  target: T[],
  incoming: T[],
  getKey: (item: T) => string | number = (item) => item.id,
) => {
  const current = new Map(target.map((item) => [getKey(item), item]))
  target.splice(
    0,
    target.length,
    ...incoming.map((item) => {
      const key = getKey(item)
      const existing = current.get(key)
      if (existing) {
        Object.assign(existing, item)
        return existing
      }
      return item
    }),
  )
}
const canRequestAnalysis = computed(() => analysisTrial.value?.status === 'completed')
const canStartHybridOptimization = computed(() =>
  analysisTrial.value?.status === 'completed'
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
  if (!analysisTrial.value) return ''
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
  const currentConfig = analysisTrial.value?.config || {}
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
const strategyGpuHint = computed(() =>
  planForm.training_mode !== 'standard'
    ? '微调和蒸馏当前固定为单次训练，所选 GPU 将用于同一个 Trial 的单卡或多卡训练。'
    : planForm.strategy === 'single'
    ? '单次训练模式下，所选 GPU 会用于同一个 Trial 的多卡训练。'
    : planForm.strategy === 'glm_bayes_search'
      ? '混合模式下固定使用单并发：每完成一个 Trial，系统先等待 AI 建议，再继续 Bayes 搜索。'
      : '自动搜索模式下，所选 GPU 会作为并发 Trial 的资源池，每个 Trial 单卡运行。'
)
const filteredTaskLeaderboard = computed(() => taskLeaderboard.value)
const advancedOverrideCount = computed(() =>
  Object.keys(advancedConfig).filter((key) => advancedConfig[key] !== ADVANCED_DEFAULTS[key as keyof typeof ADVANCED_DEFAULTS]).length,
)
const planConfigAdvancedOverrideCount = computed(() =>
  Object.keys(planConfigAdvancedConfig).filter((key) => planConfigAdvancedConfig[key] !== ADVANCED_DEFAULTS[key as keyof typeof ADVANCED_DEFAULTS]).length,
)
const searchParameterOptions = computed(() => {
  const basic = BASIC_PARAMS.map((key) => ({ label: key, value: key }))
  if (!isYolo26.value || !advancedEnabled.value) {
    return basic
  }
  return [
    ...basic,
    ...ADVANCED_FIELD_DEFS.map((field) => ({ label: field.label, value: field.key })),
  ]
})

const parseRouteNumber = (raw: unknown) => {
  if (typeof raw === 'string' && raw.trim()) {
    const parsed = Number(raw)
    return Number.isFinite(parsed) ? parsed : null
  }
  return null
}

const strategyLabel = (strategy: string) => ({
  single: '单次训练',
  grid_search: '网格搜索',
  random_search: '随机搜索',
  bayes_search: '贝叶斯优化',
  glm_bayes_search: 'GLM+Bayes',
}[strategy] || strategy)

const trainingModeLabel = (mode: string) => ({
  standard: '普通训练',
  finetune: '微调',
  distill: '蒸馏',
}[mode] || mode)

const mapPlanStatus = (status: string) => {
  if (status === 'paused') return 'stopped'
  return status
}

const getPlanProgressPercent = (plan: any) => {
  if (!plan?.total_trials) return 0
  return Math.min(100, Math.round(((plan.completed_trials || 0) / plan.total_trials) * 100))
}

const hasActiveTrialForPlan = (plan: any) =>
  currentTaskTrials.value.some((trial) =>
    Number(trial.plan_id) === Number(plan?.id)
      && RUNNING_TRIAL_STATUSES.includes(getTrialStatus(trial)),
  )

const canStartPlan = (plan: any) =>
  ['draft', 'created', 'paused', 'stopped', 'failed'].includes(String(plan?.status || ''))
    || (String(plan?.status || '') === 'running' && !hasActiveTrialForPlan(plan))

const getStartPlanLabel = (plan: any) =>
  ['failed', 'stopped'].includes(String(plan?.status || ''))
  || (String(plan?.status || '') === 'running' && !hasActiveTrialForPlan(plan))
    ? '重试'
    : '启动'

const getTrialStatus = (trial: any) => trial.live_status || trial.status

const isTrialCancellable = (trial: any) =>
  RUNNING_TRIAL_STATUSES.includes(getTrialStatus(trial))

const isTrialTerminal = (trial: any) =>
  TERMINAL_TRIAL_STATUSES.includes(getTrialStatus(trial))

const canDeleteTrialRecord = (trial: any) =>
  Boolean(trial?.id) && isTrialTerminal(trial)

const canStartTrainingRow = (row: any) =>
  row?.trial ? isTrialTerminal(row.trial) : canStartPlan(row?.plan)

const getTrainingRowStartLabel = (row: any) =>
  row?.trial ? '重试' : getStartPlanLabel(row?.plan)

const handleTrainingPlanRowClick = async (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  if (!row?.plan?.id || row.plan.id === activePlanId.value) return
  await selectPlan(row.plan.id)
}

const handleTrainingRowMoreCommand = (command: string, row: any) => {
  if (row?.plan?.id) {
    activePlanId.value = row.plan.id
  }
  if (command === 'delete-plan') {
    deleteTrainingPlan(row.plan)
    return
  }
  if (command === 'delete-trial') {
    deleteTrialRecord(row.trial)
    return
  }
  if (command === 'start-row') {
    startTrainingRow(row)
    return
  }
  if (!row?.trial) return
  if (command === 'analysis') {
    showAnalysis(row.trial)
    return
  }
  if (command === 'finetune' || command === 'distill') {
    openModeDialogFromTrial(row.trial, command)
  }
}

const getTrialProgressPercent = (trial: any) => {
  if (typeof trial.live_progress === 'number') {
    return Math.min(100, Math.max(0, Math.round(trial.live_progress * 100)))
  }
  if (getTrialStatus(trial) === 'completed') return 100
  return 0
}

const getTrialProgressLabel = (trial: any) => {
  if (trial.live_message) {
    return typeof trial.live_progress === 'number'
      ? `${trial.live_message} ${Math.round(trial.live_progress * 100)}%`
      : trial.live_message
  }
  if (getTrialStatus(trial) === 'completed') return '训练完成'
  if (getTrialStatus(trial) === 'failed') return '训练失败'
  return '等待状态'
}

const formatGpuIds = (gpuIds?: number[]) => {
  if (!gpuIds || gpuIds.length === 0) return '-'
  return gpuIds.join(',')
}

const formatTrialGpu = (trial: any) => {
  if (trial.gpu_ids?.length) return trial.gpu_ids.join(',')
  if (trial.gpu_id !== null && trial.gpu_id !== undefined) return String(trial.gpu_id)
  return '-'
}

const normalizeOomPolicy = (raw: any) => ({
  ...DEFAULT_OOM_POLICY,
  ...(raw || {}),
})

const normalizeDinoStrategy = (raw: any = {}) => ({
  ...DINO_STRATEGY_DEFAULTS,
  ...(raw || {}),
  enabled: Boolean(raw?.enabled),
  type: 'dino_weighted_sampling',
  extractor: raw?.extractor === 'dino' ? 'dino' : 'mock',
  n_clusters: Math.max(1, Number(raw?.n_clusters ?? DINO_STRATEGY_DEFAULTS.n_clusters)),
  default_weight: Math.max(0.1, Number(raw?.default_weight ?? DINO_STRATEGY_DEFAULTS.default_weight)),
  device: ['auto', 'cpu', 'cuda'].includes(String(raw?.device || 'auto')) ? String(raw?.device || 'auto') : 'auto',
  batch_size: Math.max(1, Number(raw?.batch_size ?? DINO_STRATEGY_DEFAULTS.batch_size)),
  seed: Math.max(0, Number(raw?.seed ?? DINO_STRATEGY_DEFAULTS.seed)),
  force: Boolean(raw?.force),
})

const buildDinoStrategyConfig = (raw: any) => {
  const normalized = normalizeDinoStrategy(raw)
  return normalized.enabled
    ? normalized
    : { enabled: false }
}

const isDinoStrategyEnabled = (plan: any) =>
  Boolean(plan?.config?.data_strategy?.enabled)

const getTrialOomTagType = (trial: any) => {
  if (trial?.oom_recovered) return 'success'
  if ((trial?.oom_retry_count || 0) > 0 && getTrialStatus(trial) === 'failed') return 'danger'
  if ((trial?.oom_retry_count || 0) > 0) return 'warning'
  return 'info'
}

const getTrialOomLabel = (trial: any) => {
  const retryCount = Number(trial?.oom_retry_count || 0)
  if (trial?.oom_recovered) return `已恢复 ${retryCount} 次`
  if (retryCount > 0 && getTrialStatus(trial) === 'failed') return `恢复失败 ${retryCount} 次`
  if (retryCount > 0) return `重试中 ${retryCount} 次`
  return '默认策略'
}

const getTrialOomConfigSummary = (trial: any) => {
  const origin = trial?.config || {}
  const effective = trial?.effective_config || {}
  const changes: string[] = []
  if (effective.batch !== undefined && origin.batch !== undefined && Number(effective.batch) !== Number(origin.batch)) {
    changes.push(`batch ${origin.batch}->${effective.batch}`)
  }
  if (effective.imgsz !== undefined && origin.imgsz !== undefined && Number(effective.imgsz) !== Number(origin.imgsz)) {
    changes.push(`imgsz ${origin.imgsz}->${effective.imgsz}`)
  }
  return changes.join(', ')
}

const getTrialMessage = (trial: any) => {
  if (trial?.error_message) return trial.error_message
  if (trial?.live_message) return trial.live_message
  if (trial?.oom_recovered) return `已自动恢复 ${trial.oom_retry_count || 0} 次，当前按降参配置继续或完成训练`
  if ((trial?.oom_retry_count || 0) > 0 && getTrialStatus(trial) === 'failed') {
    return trial?.oom_last_reason || '显存恢复失败'
  }
  return '-'
}

const formatGpuOption = (gpu: any) => {
  const parts = [`GPU ${gpu.id}`, gpu.name || 'Unknown']
  if (gpu.memory_used_mb !== undefined && gpu.memory_total_mb !== undefined) {
    parts.push(`${gpu.memory_used_mb}/${gpu.memory_total_mb} MB`)
  }
  if (gpu.gpu_utilization !== undefined) {
    parts.push(`利用率 ${gpu.gpu_utilization}%`)
  }
  return parts.join(' | ')
}

const summarizeConfig = (config: Record<string, any>) =>
  Object.entries(config || {})
    .slice(0, 4)
    .map(([key, value]) => `${key}=${value}`)
    .join(', ')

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

const formatMetric = (value: any) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed.toFixed(3) : '-'
}

const taskNameById = (taskId?: number | null) =>
  trainingTasks.value.find((task) => task.id === taskId)?.name || `任务 ${taskId ?? '-'}`

const formatTrialOptionLabel = (trial: any) => {
  const taskLabel = taskNameById(trial.task_id)
  return `${taskLabel} | ${trial.exp_no} | mAP50=${trial.map50 ?? '-'} | ${trial.lineage_summary || trainingModeLabel(trial.training_mode)}`
}

const findTrialById = (trialId?: number | null) =>
  projectTrials.value.find((trial) => Number(trial.id) === Number(trialId))
    || trials.value.find((trial) => Number(trial.id) === Number(trialId))

const formatDatasetVersionLabel = (versionId?: number | null) => {
  if (!versionId) return '-'
  const version = datasetVersions.value.find((item) => Number(item.id) === Number(versionId))
  if (version) return `${version.dataset_name || `Dataset ${version.dataset_id}`} / ${version.version}`
  return `数据集版本 #${versionId}`
}

const formatBaseModelLabel = (modelId?: number | null) => {
  if (!modelId) return '-'
  const model = baseModels.value.find((item) => Number(item.id) === Number(modelId))
  return model?.display_name || model?.name || `基础模型 #${modelId}`
}

const formatCompactTrialLabel = (trialId?: number | null) => {
  if (!trialId) return '-'
  const trial = findTrialById(trialId)
  if (!trial) return `Trial #${trialId}`
  return `${taskNameById(trial.task_id)} / ${trial.exp_no} / mAP50=${trial.map50 ?? '-'}`
}

const formatTeacherLabel = (source: {
  teacher_source_type?: string | null
  teacher_base_model_id?: number | null
  teacher_trial_id?: number | null
}) => {
  if (source.teacher_source_type === 'project_best') return '项目最佳 completed Trial（启动时按 mAP50 选择）'
  if (source.teacher_source_type === 'trial_artifact') return formatCompactTrialLabel(source.teacher_trial_id)
  if (source.teacher_source_type === 'base_model') return formatBaseModelLabel(source.teacher_base_model_id)
  return '未选择 Teacher'
}

const formatStudentLabel = (source: {
  base_model_id?: number | null
  init_source_type?: string | null
  init_source_trial_id?: number | null
}) => {
  const baseModel = formatBaseModelLabel(source.base_model_id)
  if (source.init_source_type === 'trial_artifact') {
    return `${baseModel}（由 ${formatCompactTrialLabel(source.init_source_trial_id)} 初始化）`
  }
  return baseModel
}

const formatStudentInitHint = (source: {
  init_source_type?: string | null
  init_source_trial_id?: number | null
}) => {
  if (source.init_source_type === 'trial_artifact') {
    return `初始权重来自 ${formatCompactTrialLabel(source.init_source_trial_id)}`
  }
  return '初始权重来自任务默认基础模型'
}

const formatPlanDatasetLabel = (plan: any) =>
  `数据集：${formatDatasetVersionLabel(plan?.dataset_version_id)}`

const formatPlanStudentLabel = (plan: any) =>
  `Student：${formatStudentLabel({
    base_model_id: plan?.base_model_id,
    init_source_type: plan?.init_source_type,
    init_source_trial_id: plan?.init_source_trial_id,
  })}`

const formatPlanDistillFlow = (plan: any) => {
  const teacher = plan?.teacher_source_summary || formatTeacherLabel({
    teacher_source_type: plan?.teacher_source_type,
    teacher_base_model_id: plan?.teacher_base_model_id,
    teacher_trial_id: plan?.teacher_trial_id,
  })
  const student = formatStudentLabel({
    base_model_id: plan?.base_model_id,
    init_source_type: plan?.init_source_type,
    init_source_trial_id: plan?.init_source_trial_id,
  })
  return `Teacher：${teacher} -> Student：${student}`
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

const getAdvancedOverrides = (config: Record<string, any> = {}) =>
  Object.fromEntries(
    Object.entries(config).filter(([key]) => !RESERVED_TRAINING_CONFIG_KEYS.includes(key)),
  )

const resetAdvancedConfig = () => {
  Object.assign(advancedConfig, ADVANCED_DEFAULTS)
  advancedEnabled.value = false
}

const resetPlanConfigAdvancedConfig = () => {
  Object.assign(planConfigAdvancedConfig, ADVANCED_DEFAULTS)
}

const resetTaskForm = (projectId = currentProjectId.value) => {
  Object.assign(taskForm, {
    id: undefined,
    project_id: projectId ?? undefined,
    name: '',
    description: '',
    dataset_version_id: undefined,
    base_model_id: undefined,
  })
}

const loadTaskForm = (task?: any) => {
  resetTaskForm(task?.project_id ?? currentProjectId.value)
  if (!task) return
  taskForm.id = task.id
  taskForm.project_id = task.project_id
  taskForm.name = task.name || ''
  taskForm.description = task.description || ''
  taskForm.dataset_version_id = task.dataset_version_id
  taskForm.base_model_id = task.base_model_id
}

const resetPlanConfigForm = () => {
  planConfigForm.id = null
  planConfigForm.name = ''
  planConfigForm.status = ''
  planConfigForm.training_mode = 'standard'
  planConfigForm.strategy = 'single'
  planConfigForm.dataset_version_id = undefined
  planConfigForm.base_model_id = undefined
  planConfigForm.init_source_type = 'base_model'
  planConfigForm.init_source_trial_id = undefined
  planConfigForm.teacher_source_type = ''
  planConfigForm.teacher_base_model_id = undefined
  planConfigForm.teacher_trial_id = undefined
  planConfigForm.freeze_mode = 'none'
  planConfigForm.freeze_layers_text = ''
  Object.assign(planConfigForm.distill_config, DISTILL_DEFAULTS)
  Object.assign(planConfigForm.oom_policy, DEFAULT_OOM_POLICY)
  Object.assign(planConfigForm.data_strategy, DINO_STRATEGY_DEFAULTS)
  planConfigForm.config.epochs = 100
  planConfigForm.config.imgsz = 640
  planConfigForm.config.batch = 16
  planConfigAdvancedEnabled.value = false
  resetPlanConfigAdvancedConfig()
}

const loadPlanConfigForm = (plan: any) => {
  resetPlanConfigForm()
  planConfigForm.id = plan.id
  planConfigForm.name = plan.name || ''
  planConfigForm.status = plan.status || ''
  planConfigForm.training_mode = plan.training_mode || 'standard'
  planConfigForm.strategy = plan.strategy || 'single'
  planConfigForm.dataset_version_id = plan.dataset_version_id
  planConfigForm.base_model_id = plan.base_model_id
  planConfigForm.init_source_type = plan.init_source_type || 'base_model'
  planConfigForm.init_source_trial_id = plan.init_source_trial_id
  planConfigForm.teacher_source_type = plan.teacher_source_type || ''
  planConfigForm.teacher_base_model_id = plan.teacher_base_model_id
  planConfigForm.teacher_trial_id = plan.teacher_trial_id
  planConfigForm.freeze_mode = plan.freeze_mode || 'none'
  planConfigForm.freeze_layers_text = Array.isArray(plan.freeze_layers) ? plan.freeze_layers.join(', ') : ''
  Object.assign(planConfigForm.distill_config, DISTILL_DEFAULTS, plan.distill_config || {})
  Object.assign(planConfigForm.oom_policy, normalizeOomPolicy(plan.oom_policy || plan.config?.oom_policy))
  Object.assign(planConfigForm.data_strategy, normalizeDinoStrategy(plan.config?.data_strategy))
  planConfigForm.config.epochs = Number(plan.config?.epochs ?? 100)
  planConfigForm.config.imgsz = Number(plan.config?.imgsz ?? 640)
  planConfigForm.config.batch = Number(plan.config?.batch ?? 16)

  const advancedOverrides = getAdvancedOverrides(plan.config || {})
  planConfigAdvancedEnabled.value = Object.keys(advancedOverrides).length > 0
  Object.assign(planConfigAdvancedConfig, ADVANCED_DEFAULTS, advancedOverrides)
}

const parseScalar = (raw: string) => {
  const trimmed = raw.trim()
  if (trimmed === 'true') return true
  if (trimmed === 'false') return false
  const asNumber = Number(trimmed)
  return Number.isNaN(asNumber) ? trimmed : asNumber
}

const parseListText = (text: string) =>
  text
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
    .map(parseScalar)

const parseFreezeLayersText = (text: string) =>
  text
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)

const addSearchRow = () => {
  searchRows.value.push({
    id: Date.now() + Math.random(),
    key: searchParameterOptions.value[0]?.value || 'epochs',
    type: 'categorical',
    valuesText: '',
    min: undefined,
    max: undefined,
    step: 1,
    log: false,
  })
}

const removeSearchRow = (id: number) => {
  searchRows.value = searchRows.value.filter((row) => row.id !== id)
}

const buildSearchSpace = () => {
  const result: Record<string, any> = {}
  for (const row of searchRows.value) {
    if (!row.key) continue
    if (planForm.strategy === 'grid_search') {
      const values = parseListText(row.valuesText)
      if (values.length > 0) {
        result[row.key] = values
      }
      continue
    }
    if (row.type === 'categorical') {
      const values = parseListText(row.valuesText)
      if (values.length > 0) {
        result[row.key] = { type: 'categorical', choices: values }
      }
      continue
    }
    if (row.min === undefined || row.max === undefined) continue
    result[row.key] = {
      type: row.type,
      min: Number(row.min),
      max: Number(row.max),
      step: row.step ? Number(row.step) : undefined,
      log: row.type === 'float' ? Boolean(row.log) : undefined,
    }
  }
  return result
}

const buildPlanPayload = () => {
  const config: Record<string, any> = {
    epochs: planForm.config.epochs,
    imgsz: planForm.config.imgsz,
    batch: planForm.config.batch,
    oom_policy: normalizeOomPolicy(planForm.oom_policy),
  }
  if (isYolo26.value && advancedEnabled.value) {
    Object.assign(config, advancedConfig)
  }
  config.data_strategy = buildDinoStrategyConfig(planForm.data_strategy)

  return {
    project_id: planForm.project_id,
    task_id: planForm.task_id,
    name: planForm.name.trim(),
    dataset_version_id: planForm.dataset_version_id,
    base_model_id: planForm.base_model_id,
    training_mode: planForm.training_mode,
    strategy: planForm.strategy,
    gpu_ids: planForm.gpu_ids,
    max_parallel_trials: ['single', 'glm_bayes_search'].includes(planForm.strategy) ? 1 : planForm.max_parallel_trials,
    max_trials: planForm.strategy === 'single' ? undefined : planForm.max_trials,
    max_duration_minutes: planForm.strategy === 'single' ? undefined : planForm.max_duration_minutes,
    init_source_type: planForm.training_mode === 'standard' ? 'base_model' : planForm.init_source_type,
    init_source_trial_id: planForm.training_mode === 'standard' || planForm.init_source_type !== 'trial_artifact' ? undefined : planForm.init_source_trial_id,
    teacher_source_type: planForm.training_mode !== 'distill' ? undefined : planForm.teacher_source_type,
    teacher_base_model_id: planForm.training_mode !== 'distill' || planForm.teacher_source_type !== 'base_model' ? undefined : planForm.teacher_base_model_id,
    teacher_trial_id: planForm.training_mode !== 'distill' || planForm.teacher_source_type !== 'trial_artifact' ? undefined : planForm.teacher_trial_id,
    freeze_mode: planForm.training_mode !== 'finetune' ? 'none' : planForm.freeze_mode,
    freeze_layers: planForm.training_mode !== 'finetune' || planForm.freeze_mode !== 'custom' ? [] : parseFreezeLayersText(planForm.freeze_layers_text),
    distill_config: planForm.training_mode !== 'distill'
      ? { ...DISTILL_DEFAULTS, enabled: false }
      : { ...planForm.distill_config, enabled: true },
    config,
    search_space: planForm.strategy === 'single' ? {} : buildSearchSpace(),
    notes: '',
  }
}

const buildPlanConfigPayload = () => {
  const config: Record<string, any> = {
    epochs: planConfigForm.config.epochs,
    imgsz: planConfigForm.config.imgsz,
    batch: planConfigForm.config.batch,
    oom_policy: normalizeOomPolicy(planConfigForm.oom_policy),
  }
  if (planConfigIsYolo26.value && planConfigAdvancedEnabled.value) {
    Object.assign(config, planConfigAdvancedConfig)
  }
  config.data_strategy = buildDinoStrategyConfig(planConfigForm.data_strategy)
  return {
    config,
    training_mode: planConfigForm.training_mode,
    init_source_type: planConfigForm.training_mode === 'standard' ? 'base_model' : planConfigForm.init_source_type,
    init_source_trial_id: planConfigForm.training_mode === 'standard' || planConfigForm.init_source_type !== 'trial_artifact' ? undefined : planConfigForm.init_source_trial_id,
    teacher_source_type: planConfigForm.training_mode !== 'distill' ? undefined : planConfigForm.teacher_source_type,
    teacher_base_model_id: planConfigForm.training_mode !== 'distill' || planConfigForm.teacher_source_type !== 'base_model' ? undefined : planConfigForm.teacher_base_model_id,
    teacher_trial_id: planConfigForm.training_mode !== 'distill' || planConfigForm.teacher_source_type !== 'trial_artifact' ? undefined : planConfigForm.teacher_trial_id,
    freeze_mode: planConfigForm.training_mode !== 'finetune' ? 'none' : planConfigForm.freeze_mode,
    freeze_layers: planConfigForm.training_mode !== 'finetune' || planConfigForm.freeze_mode !== 'custom' ? [] : parseFreezeLayersText(planConfigForm.freeze_layers_text),
    distill_config: planConfigForm.training_mode !== 'distill'
      ? { ...DISTILL_DEFAULTS, enabled: false }
      : { ...planConfigForm.distill_config, enabled: true },
  }
}

const resetPlanForm = (projectId = currentProjectId.value) => {
  Object.assign(planForm, {
    project_id: projectId ?? undefined,
    task_id: currentTaskId.value ?? undefined,
    name: '',
    dataset_version_id: currentTask.value?.dataset_version_id,
    base_model_id: currentTask.value?.base_model_id,
    training_mode: 'standard',
    strategy: 'single',
    gpu_ids: [],
    max_parallel_trials: 1,
    max_trials: undefined,
    max_duration_minutes: undefined,
    init_source_type: 'base_model',
    init_source_trial_id: undefined,
    teacher_source_type: 'project_best',
    teacher_base_model_id: undefined,
    teacher_trial_id: undefined,
    freeze_mode: 'none',
    freeze_layers_text: '',
    distill_config: {
      ...DISTILL_DEFAULTS,
    },
    oom_policy: {
      ...DEFAULT_OOM_POLICY,
    },
    data_strategy: {
      ...DINO_STRATEGY_DEFAULTS,
    },
    config: {
      epochs: 100,
      imgsz: 640,
      batch: 16,
    },
  })
  searchRows.value = []
  resetAdvancedConfig()
}

const loadProjectAutoTuneForm = (payload?: any) => {
  const config = payload?.config || {}
  for (const channel of ['standard', 'distill'] as AutoTuneChannel[]) {
    const source = config[channel] || (channel === 'standard' ? config : {})
    Object.assign(projectAutoTuneForm[channel], {
      max_rounds: Number(source.max_rounds ?? 10),
      max_budget_minutes: source.max_budget_minutes === null ? 1440 : Number(source.max_budget_minutes ?? 1440),
      no_improve_rounds: Number(source.no_improve_rounds ?? 3),
      improvement_threshold: Number(source.improvement_threshold ?? 0.001),
      dataset_policy: String(source.dataset_policy || 'latest'),
      init_source_type: String(source.init_source_type || 'base_model'),
      init_source_trial_id: source.init_source_trial_id ?? undefined,
      teacher_source_type: String(source.teacher_source_type || 'project_best'),
      teacher_base_model_id: source.teacher_base_model_id ?? undefined,
      teacher_trial_id: source.teacher_trial_id ?? undefined,
    })
    Object.assign(projectAutoTuneForm[channel].distill_config, DISTILL_DEFAULTS, source.distill_config || {})
  }
}

const loadProjectAutoTune = async (projectId: number, options?: { silent?: boolean }) => {
  const silent = options?.silent ?? false
  if (!silent) projectAutoTuneLoading.value = true
  try {
    const response = await api.training_tasks.getAutoTune(projectId)
    projectAutoTune.value = response.data
    if (!projectAutoTuneDialogVisible.value) {
      loadProjectAutoTuneForm(response.data)
    }
  } finally {
    if (!silent) projectAutoTuneLoading.value = false
  }
}

const openProjectAutoTuneDialog = (channel: AutoTuneChannel = 'standard') => {
  loadProjectAutoTuneForm(projectAutoTune.value)
  projectAutoTuneDialogChannel.value = channel
  projectAutoTuneDialogVisible.value = true
}

const saveProjectAutoTune = async () => {
  if (!currentTaskId.value) return
  projectAutoTuneSaving.value = true
  try {
    const response = await api.training_tasks.updateAutoTune(currentTaskId.value, {
      standard: {
        max_rounds: projectAutoTuneForm.standard.max_rounds,
        max_budget_minutes: projectAutoTuneForm.standard.max_budget_minutes,
        no_improve_rounds: projectAutoTuneForm.standard.no_improve_rounds,
        improvement_threshold: projectAutoTuneForm.standard.improvement_threshold,
        dataset_policy: projectAutoTuneForm.standard.dataset_policy,
      },
      distill: {
        max_rounds: projectAutoTuneForm.distill.max_rounds,
        max_budget_minutes: projectAutoTuneForm.distill.max_budget_minutes,
        no_improve_rounds: projectAutoTuneForm.distill.no_improve_rounds,
        improvement_threshold: projectAutoTuneForm.distill.improvement_threshold,
        dataset_policy: projectAutoTuneForm.distill.dataset_policy,
        init_source_type: projectAutoTuneForm.distill.init_source_type,
        init_source_trial_id: projectAutoTuneForm.distill.init_source_trial_id || null,
        teacher_source_type: projectAutoTuneForm.distill.teacher_source_type,
        teacher_base_model_id: projectAutoTuneForm.distill.teacher_base_model_id || null,
        teacher_trial_id: projectAutoTuneForm.distill.teacher_trial_id || null,
        distill_config: {
          ...projectAutoTuneForm.distill.distill_config,
          enabled: true,
        },
      },
    })
    projectAutoTune.value = response.data
    loadProjectAutoTuneForm(response.data)
    projectAutoTuneDialogVisible.value = false
    ElMessage.success('任务级自动调优配置已保存')
  } finally {
    projectAutoTuneSaving.value = false
  }
}

const handleProjectAutoTuneSwitch = async (channel: AutoTuneChannel, enabled: boolean) => {
  if (!currentTaskId.value) return
  projectAutoTuneSwitchingChannel.value = channel
  try {
    const response = enabled
      ? await api.training_tasks.enableAutoTune(currentTaskId.value, channel)
      : await api.training_tasks.disableAutoTune(currentTaskId.value, channel)
    projectAutoTune.value = response.data
    loadProjectAutoTuneForm(response.data)
    ElMessage.success(enabled ? '该通道自动调优已开启' : '该通道自动调优已关闭')
  } catch {
    await loadProjectAutoTune(currentTaskId.value, { silent: true })
  } finally {
    projectAutoTuneSwitchingChannel.value = ''
  }
}

const runNextProjectAutoTune = async (channel: AutoTuneChannel) => {
  if (!currentTaskId.value) return
  projectAutoTuneRunningChannel.value = channel
  try {
    await api.training_tasks.runNextAutoTune(currentTaskId.value, channel)
    await loadProjectAutoTune(currentTaskId.value, { silent: true })
    ElMessage.success('已触发下一轮任务级自动调优')
  } finally {
    projectAutoTuneRunningChannel.value = ''
  }
}

const loadTaskLeaderboard = async (taskId: number, options?: { silent?: boolean }) => {
  const silent = options?.silent ?? false
  if (!silent) taskLeaderboardLoading.value = true
  try {
    const response = await api.training_tasks.getLeaderboard(taskId)
    if (silent) {
      mergeListByKey(taskLeaderboard.value, response.data || [], (item) => item.trial_id)
    } else {
      taskLeaderboard.value = response.data || []
    }
  } finally {
    if (!silent) taskLeaderboardLoading.value = false
  }
}

const loadTrainingProjectOverview = async (options?: { silent?: boolean }) => {
  const silent = options?.silent ?? false
  if (!silent) trainingCenterLoading.value = true
  try {
    const response = await api.training_tasks.getProjectOverview()
    if (silent) {
      mergeListByKey(trainingProjectOverview.value, response.data || [], (item) => item.project_id)
    } else {
      trainingProjectOverview.value = response.data || []
    }
  } finally {
    if (!silent) trainingCenterLoading.value = false
  }
}

const openTrainingProject = (projectId: number) => {
  router.push(buildProjectTrainingCenterLocation(projectId))
}

const syncTrainingRoute = async (projectId: number, taskId?: number | null) => {
  const queryProjectId = String(projectId)
  const queryTaskId = taskId ? String(taskId) : undefined
  if (
    route.path === '/training'
    && route.query.project_id === queryProjectId
    && String(route.query.task_id || '') === String(queryTaskId || '')
    && String(route.query.plan_id || '') === String(activePlanId.value || '')
  ) {
    return
  }
  await router.replace(buildProjectTrainingCenterLocation(projectId, {
    ...(queryTaskId ? { task_id: queryTaskId } : {}),
    ...(activePlanId.value ? { plan_id: activePlanId.value } : {}),
  }))
}

const loadDatasetVersionsForProject = async (projectId: number) => {
  const scopedDatasets = datasets.value.filter((dataset) => dataset.project_id === projectId)
  if (scopedDatasets.length === 0) {
    datasetVersions.value = []
    return
  }
  const versionLists = await Promise.all(scopedDatasets.map((dataset) => api.dataset.getVersions(String(dataset.id))))
  datasetVersions.value = versionLists.flatMap((response, index) =>
    response.data.map((version: any) => ({
      ...version,
      dataset_name: scopedDatasets[index]?.name || `Dataset ${version.dataset_id}`,
    })),
  )
}

const loadTrainingTasks = async (projectId: number) => {
  const response = await api.training_tasks.getList({ project_id: projectId, page_size: 200 })
  trainingTasks.value = response.data.items || []
}

const refreshTrainingTasks = async (projectId: number) => {
  const response = await api.training_tasks.getList({ project_id: projectId, page_size: 200 })
  mergeListByKey(trainingTasks.value, response.data.items || [])
}

const resolveProjectContext = async (
  projectItems: any[],
  options?: { projectId?: number | null; preferredPlanId?: number | null },
) => {
  const explicitProjectId = options?.projectId ?? resolveProjectIdFromRoute(route)
  const preferredPlanId = options?.preferredPlanId ?? parseRouteNumber(route.params.id)

  if (explicitProjectId && projectItems.some((project) => project.id === explicitProjectId)) {
    return {
      projectId: explicitProjectId,
      preferredPlanId,
      invalidProjectId: false,
    }
  }

  if (preferredPlanId) {
    try {
      const response = await api.training_plans.getDetail(String(preferredPlanId))
      const planProjectId = Number(response.data.project_id)
      if (projectItems.some((project) => project.id === planProjectId)) {
        return {
          projectId: planProjectId,
          preferredPlanId,
          invalidProjectId: explicitProjectId !== null,
        }
      }
    } catch {
      // Keep the page usable by falling back to the first available project.
    }
  }

  return {
    projectId: projectItems[0]?.id ?? null,
    preferredPlanId: null,
    invalidProjectId: explicitProjectId !== null,
  }
}

const resolveTaskContext = (taskItems: any[], explicitTaskId?: number | null) => {
  const routeTaskId = explicitTaskId ?? resolveTaskIdFromRoute(route)
  if (routeTaskId && taskItems.some((task) => task.id === routeTaskId)) {
    return routeTaskId
  }
  if (currentTaskId.value && taskItems.some((task) => task.id === currentTaskId.value)) {
    return currentTaskId.value
  }
  return taskItems[0]?.id ?? null
}

const PROJECT_TRIALS_PAGE_SIZE = 100
const PROJECT_TRIALS_MAX_ITEMS = 1000

const loadProjectTrials = async (projectId: number) => {
  const items: any[] = []
  let page = 1
  let total = 0

  do {
    const response = await api.trials.getList({
      project_id: projectId,
      page,
      page_size: PROJECT_TRIALS_PAGE_SIZE,
    })
    const pageItems = response.data.items || []
    total = Number(response.data.total || 0)
    items.push(...pageItems)
    if (pageItems.length < PROJECT_TRIALS_PAGE_SIZE) {
      break
    }
    page += 1
  } while (items.length < total && items.length < PROJECT_TRIALS_MAX_ITEMS)

  return items
}

const refreshProjectTrials = async (projectId: number) => {
  const items = await loadProjectTrials(projectId)
  mergeListByKey(projectTrials.value, items)
}

const loadPageData = async (options?: {
  silent?: boolean
  projectId?: number | null
  taskId?: number | null
  preferredPlanId?: number | null
  syncRoute?: boolean
}) => {
  const routePlanId = parseRouteNumber(route.query.plan_id) ?? parseRouteNumber(route.params.id)
  const hasProjectContext = Boolean(options?.projectId ?? resolveProjectIdFromRoute(route))
  const hasPlanContext = Boolean(options?.preferredPlanId ?? routePlanId)
  if (!hasProjectContext && !hasPlanContext && route.path === '/training' && !route.query.project_id) {
    currentProjectId.value = null
    currentTaskId.value = null
    activePlanId.value = null
    plans.value = []
    trials.value = []
    projectTrials.value = []
    trainingTasks.value = []
    taskLeaderboard.value = []
    projectAutoTune.value = null
    await loadTrainingProjectOverview()
    return
  }
  const silent = options?.silent ?? false
  if (!silent) loading.value = true
  try {
    const [projectsRes, modelsRes, gpusRes] = await Promise.all([
      api.project.getList({ page_size: 100 }),
      api.baseModels.getList({ page_size: 100 }),
      api.system.getGpus(),
    ])
    projects.value = projectsRes.data.items
    baseModels.value = modelsRes.data.items
    gpuOptions.value = gpusRes.data

    if (projects.value.length === 0) {
      currentProjectId.value = null
      currentTaskId.value = null
      plans.value = []
      trials.value = []
      projectTrials.value = []
      trainingTasks.value = []
      taskLeaderboard.value = []
      projectAutoTune.value = null
      datasets.value = []
      datasetVersions.value = []
      activePlanId.value = null
      resetPlanForm(null)
      lastRefreshAt.value = new Date()
      return
    }

    const context = await resolveProjectContext(projects.value, {
      projectId: options?.projectId,
      preferredPlanId: options?.preferredPlanId,
    })
    if (!context.projectId) {
      return
    }

    currentProjectId.value = context.projectId
    planForm.project_id = context.projectId
    if (context.invalidProjectId && !silent) {
      ElMessage.warning('项目不存在，已切换到默认项目')
    }

    const [datasetsRes, projectTrialsItems] = await Promise.all([
      api.dataset.getList({ project_id: context.projectId, page_size: 100 }),
      loadProjectTrials(context.projectId),
    ])
    datasets.value = datasetsRes.data.items
    projectTrials.value = projectTrialsItems
    if (!silent || dialogVisible.value) {
      await loadDatasetVersionsForProject(context.projectId)
    }
    await loadTrainingTasks(context.projectId)

    const nextTaskId = resolveTaskContext(trainingTasks.value, options?.taskId)
    currentTaskId.value = nextTaskId
    planForm.task_id = nextTaskId ?? undefined

    if (options?.syncRoute !== false) {
      await syncTrainingRoute(context.projectId, nextTaskId)
    }

    if (!nextTaskId) {
      plans.value = []
      trials.value = []
      taskLeaderboard.value = []
      projectAutoTune.value = null
      activePlanId.value = null
      lastRefreshAt.value = new Date()
      return
    }

    const [plansRes, autoTuneRes] = await Promise.all([
      api.training_plans.getList({ project_id: context.projectId, task_id: nextTaskId, page_size: 100 }),
      api.training_tasks.getAutoTune(nextTaskId),
    ])
    plans.value = plansRes.data.items
    projectAutoTune.value = autoTuneRes.data
    loadProjectAutoTuneForm(autoTuneRes.data)

    const nextPlanId = context.preferredPlanId && plans.value.some((plan) => plan.id === context.preferredPlanId)
      ? context.preferredPlanId
      : activePlanId.value && plans.value.some((plan) => plan.id === activePlanId.value)
        ? activePlanId.value
        : plans.value[0]?.id ?? null
    activePlanId.value = nextPlanId

    if (nextPlanId) {
      await Promise.all([
        loadTrials(nextPlanId, { silent: true }),
        loadTaskLeaderboard(nextTaskId, { silent: true }),
      ])
    } else {
      trials.value = []
      await Promise.all([
        loadTaskLeaderboard(nextTaskId, { silent }),
      ])
    }
    lastRefreshAt.value = new Date()
  } finally {
    loading.value = false
  }
}

const handleProjectContextChange = async (projectId: number) => {
  activePlanId.value = null
  currentTaskId.value = null
  await loadPageData({ projectId, taskId: null, syncRoute: true })
  resetPlanForm(projectId)
}

const handleTaskContextChange = async (taskId: number) => {
  activePlanId.value = null
  currentTaskId.value = taskId
  await loadPageData({ projectId: currentProjectId.value, taskId, syncRoute: true })
  resetPlanForm(currentProjectId.value)
}

const selectPlan = async (planId: number) => {
  activePlanId.value = planId
  await Promise.all([
    loadTrials(planId),
    ...(currentTaskId.value ? [loadTaskLeaderboard(currentTaskId.value, { silent: true })] : []),
  ])
}

const openCreateTaskDialog = async () => {
  if (!currentProjectId.value) {
    ElMessage.warning('请先选择项目')
    return
  }
  taskDialogMode.value = 'create'
  resetTaskForm(currentProjectId.value)
  await loadDatasetVersionsForProject(currentProjectId.value)
  taskDialogVisible.value = true
}

const openEditTaskDialog = async () => {
  if (!currentProjectId.value || !currentTask.value) {
    ElMessage.warning('请先选择训练任务')
    return
  }
  taskDialogMode.value = 'edit'
  loadTaskForm(currentTask.value)
  await loadDatasetVersionsForProject(currentProjectId.value)
  taskDialogVisible.value = true
}

const saveTask = async () => {
  if (!taskForm.project_id || !taskForm.name.trim() || !taskForm.dataset_version_id || !taskForm.base_model_id) {
    ElMessage.warning('请完整填写训练任务信息')
    return
  }
  taskSubmitting.value = true
  try {
    let nextTaskId = currentTaskId.value
    if (taskDialogMode.value === 'edit' && taskForm.id) {
      const response = await api.training_tasks.update(taskForm.id, {
        name: taskForm.name.trim(),
        description: taskForm.description,
        dataset_version_id: taskForm.dataset_version_id,
        base_model_id: taskForm.base_model_id,
      })
      nextTaskId = response.data.id
    } else {
      const response = await api.training_tasks.create({
        project_id: taskForm.project_id,
        name: taskForm.name.trim(),
        description: taskForm.description,
        dataset_version_id: taskForm.dataset_version_id,
        base_model_id: taskForm.base_model_id,
      })
      nextTaskId = response.data.id
    }
    taskDialogVisible.value = false
    await loadPageData({
      projectId: currentProjectId.value,
      taskId: nextTaskId,
      syncRoute: true,
    })
    ElMessage.success(taskDialogMode.value === 'edit' ? '训练任务已更新' : '训练任务已创建')
  } finally {
    taskSubmitting.value = false
  }
}

const openCreateDialog = async () => {
  if (!currentProjectId.value || !currentTaskId.value) {
    ElMessage.warning('请先选择训练任务')
    return
  }
  resetPlanForm(currentProjectId.value)
  planForm.task_id = currentTaskId.value
  planForm.dataset_version_id = currentTask.value?.dataset_version_id
  planForm.base_model_id = currentTask.value?.base_model_id
  await loadDatasetVersionsForProject(currentProjectId.value)
  dialogVisible.value = true
}

const openModeDialogFromTrial = async (trial: any, mode: 'finetune' | 'distill') => {
  if (!currentProjectId.value || !currentTaskId.value || !activePlan.value) return
  resetPlanForm(currentProjectId.value)
  planForm.task_id = currentTaskId.value
  await loadDatasetVersionsForProject(currentProjectId.value)
  planForm.name = `${mode === 'finetune' ? '微调' : '蒸馏'}-${trial.exp_no}-${new Date().toISOString().slice(11, 19).replace(/:/g, '')}`
  planForm.dataset_version_id = currentTask.value?.dataset_version_id
  planForm.base_model_id = currentTask.value?.base_model_id
  planForm.training_mode = mode
  planForm.strategy = 'single'
  planForm.gpu_ids = activePlan.value.gpu_ids?.length ? [...activePlan.value.gpu_ids] : []
  planForm.config = {
    epochs: Number(trial.config?.epochs ?? activePlan.value.config?.epochs ?? 100),
    imgsz: Number(trial.config?.imgsz ?? activePlan.value.config?.imgsz ?? 640),
    batch: Number(trial.config?.batch ?? activePlan.value.config?.batch ?? 16),
  }
  if (mode === 'finetune') {
    planForm.init_source_type = 'trial_artifact'
    planForm.init_source_trial_id = trial.id
    planForm.freeze_mode = 'none'
  } else {
    planForm.teacher_source_type = 'trial_artifact'
    planForm.teacher_trial_id = trial.id
    planForm.init_source_type = 'base_model'
  }
  dialogVisible.value = true
}

const showPlanConfig = (plan: any) => {
  loadPlanConfigForm(plan)
  planConfigDialogVisible.value = true
}

const savePlanConfig = async () => {
  if (!planConfigForm.id) return
  planConfigSubmitting.value = true
  try {
    await api.training_plans.update(String(planConfigForm.id), buildPlanConfigPayload())
    planConfigAdvancedDialogVisible.value = false
    planConfigDialogVisible.value = false
    await loadPageData()
    ElMessage.success('训练计划配置已更新')
  } finally {
    planConfigSubmitting.value = false
  }
}

const createPlan = async () => {
  if (!planForm.project_id || !planForm.task_id || !planForm.name.trim() || !planForm.dataset_version_id || !planForm.base_model_id || planForm.gpu_ids.length === 0) {
    ElMessage.warning('请完整填写训练计划信息')
    return
  }
  if ((planForm.training_mode === 'finetune' || planForm.training_mode === 'distill') && !isYolo26.value) {
    ElMessage.warning('微调和蒸馏当前仅支持 YOLO26')
    return
  }
  if (planForm.training_mode === 'finetune' && planForm.init_source_type === 'trial_artifact' && !planForm.init_source_trial_id) {
    ElMessage.warning('请选择用于微调初始化的历史 Trial')
    return
  }
  if (planForm.training_mode === 'finetune' && planForm.freeze_mode === 'custom' && parseFreezeLayersText(planForm.freeze_layers_text).length === 0) {
    ElMessage.warning('自定义冻结模式需要填写层索引')
    return
  }
  if (planForm.training_mode === 'distill' && planForm.teacher_source_type === 'base_model' && !planForm.teacher_base_model_id) {
    ElMessage.warning('请选择 teacher 基础模型')
    return
  }
  if (planForm.training_mode === 'distill' && planForm.teacher_source_type === 'trial_artifact' && !planForm.teacher_trial_id) {
    ElMessage.warning('请选择 teacher Trial')
    return
  }
  if (planForm.strategy !== 'single' && searchRows.value.length === 0) {
    ElMessage.warning('自动搜索模式必须配置搜索空间')
    return
  }
  submitting.value = true
  try {
    await api.training_plans.create(buildPlanPayload())
    dialogVisible.value = false
    resetPlanForm(currentProjectId.value)
    await loadPageData({ projectId: currentProjectId.value, taskId: currentTaskId.value, syncRoute: false })
    ElMessage.success('训练计划已创建')
  } finally {
    submitting.value = false
  }
}

const loadTrials = async (planId: number, options?: { silent?: boolean }) => {
  const silent = options?.silent ?? false
  if (!silent) trialsLoading.value = true
  try {
    const response = await api.trials.getList({ plan_id: planId, page_size: 100 })
    if (silent) {
      mergeListByKey(trials.value, response.data.items || [])
    } else {
      trials.value = response.data.items || []
    }
    lastRefreshAt.value = new Date()
  } finally {
    if (!silent) trialsLoading.value = false
  }
}

const startPlan = async (planId: number) => {
  await api.training_plans.start(String(planId))
  await loadPageData()
  ElMessage.success('训练已启动')
}

const startTrainingRow = async (row: any) => {
  if (!row?.plan?.id) return
  if (row.trial) {
    await api.training_plans.cloneStart(row.plan.id, row.trial.id)
    await loadPageData({
      projectId: currentProjectId.value,
      taskId: currentTaskId.value,
      syncRoute: true,
    })
    ElMessage.success('已创建独立训练计划并启动')
    return
  }
  await startPlan(row.plan.id)
}

const stopPlan = async (planId: number) => {
  await api.training_plans.stop(String(planId))
  await loadPageData()
  ElMessage.success('训练已暂停')
}

const deleteTrainingPlan = async (plan: any) => {
  if (!plan?.id || deletingPlanId.value === plan.id) return
  try {
    await ElMessageBox.confirm(
      `确认删除训练计划「${plan.name || plan.id}」？该操作会删除该计划及其 Trials 记录，运行中的计划请先暂停。`,
      '删除训练计划',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      },
    )
  } catch {
    return
  }

  deletingPlanId.value = plan.id
  try {
    await api.training_plans.delete(plan.id)
    if (activePlanId.value === plan.id) {
      activePlanId.value = null
    }
    trials.value = trials.value.filter((trial) => Number(trial.plan_id) !== Number(plan.id))
    projectTrials.value = projectTrials.value.filter((trial) => Number(trial.plan_id) !== Number(plan.id))
    await loadPageData({
      projectId: currentProjectId.value,
      taskId: currentTaskId.value,
      syncRoute: true,
    })
    ElMessage.success('训练计划已删除')
  } finally {
    deletingPlanId.value = null
  }
}

const deleteTrialRecord = async (trial: any) => {
  if (!trial?.id || deletingTrialId.value === trial.id) return
  if (!canDeleteTrialRecord(trial)) {
    ElMessage.warning('运行中的任务请先停止后再删除')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确认删除本次训练记录「${trial.exp_no || `Trial #${trial.id}`}」？该操作会同时删除日志、权重和结果文件。`,
      '删除训练记录',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      },
    )
  } catch {
    return
  }

  deletingTrialId.value = trial.id
  try {
    await api.trials.delete(trial.id)
    trials.value = trials.value.filter((item) => Number(item.id) !== Number(trial.id))
    projectTrials.value = projectTrials.value.filter((item) => Number(item.id) !== Number(trial.id))
    if (currentLogTrialId.value === trial.id) {
      currentLogTrialId.value = null
      currentLog.value = ''
      logDrawerVisible.value = false
    }
    if (analysisTrial.value?.id === trial.id) {
      analysisTrial.value = null
      analysisData.value = null
      analysisDialogVisible.value = false
    }
    await loadPageData({
      projectId: currentProjectId.value,
      taskId: currentTaskId.value,
      syncRoute: true,
    })
    ElMessage.success('训练记录已删除')
  } finally {
    deletingTrialId.value = null
  }
}

const cancelTrial = async (trialId: number) => {
  await api.trials.cancel(String(trialId))
  if (currentProjectId.value) {
    await refreshProjectTrials(currentProjectId.value)
  }
  if (activePlanId.value) {
    await loadTrials(activePlanId.value)
    if (currentTaskId.value) {
      await loadTaskLeaderboard(currentTaskId.value, { silent: true })
    }
  }
  ElMessage.success('Trial 已停止')
}

const handleTaskLeaderboardRowClick = async (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  if (!row?.plan_id || row.plan_id === activePlanId.value) return
  await selectPlan(row.plan_id)
}

const openTaskExperimentComparison = () => {
  if (!currentProjectId.value || !currentTaskId.value) return
  router.push(buildProjectWorkspaceLocation(currentProjectId.value, 'evaluations', {
    task_id: currentTaskId.value,
    tab: 'comparison',
    mode: 'task_trials',
  }))
}

const openTaskModelScoring = () => {
  if (!currentProjectId.value) return
  router.push(buildProjectWorkspaceLocation(currentProjectId.value, 'evaluations', {
    tab: 'scoring',
    ...(currentTaskId.value ? { task_id: currentTaskId.value } : {}),
  }))
}

const openModelTestingCenter = () => {
  if (!currentProjectId.value) return
  router.push(buildProjectWorkspaceLocation(currentProjectId.value, 'evaluations'))
}

const getTaskLeaderboardRowClassName = ({ row }: { row: any }) =>
  row?.plan_id === activePlanId.value ? 'is-active-plan-row' : ''

const fetchLog = async (trialId: number) => {
  const response = await api.trials.getLogs(String(trialId), {
    tail_bytes: LOG_TAIL_BYTES,
    tail_lines: LOG_TAIL_LINES,
  })
  currentLog.value = response.data.log
  activeLogTrialStatus.value = response.data.status
  activeLogUpdatedAt.value = response.data.updated_at
  activeLogTruncated.value = Boolean(response.data.truncated)
  activeLogFileSize.value = Number(response.data.file_size || 0)
  activeLogProgress.value = typeof response.data.live_progress === 'number' ? response.data.live_progress : null
  activeLogProgressMessage.value = response.data.live_message || ''
  activeLogMetrics.value = response.data.live_metrics || {}
}

const fetchAnalysis = async (trialId: number) => {
  const response = await api.trials.getAnalysis(String(trialId))
  analysisData.value = response.data
}

const showLogs = async (trialId: number) => {
  currentLogTrialId.value = trialId
  await fetchLog(trialId)
  logDrawerVisible.value = true
}

const showAnalysis = async (trial: any) => {
  analysisTrial.value = trial
  analysisLoading.value = true
  analysisDialogVisible.value = true
  try {
    await fetchAnalysis(trial.id)
  } finally {
    analysisLoading.value = false
  }
}

const requestAnalysis = async () => {
  if (!analysisTrial.value) return
  analysisSubmitting.value = true
  try {
    await api.trials.createAnalysis(analysisTrial.value.id)
    analysisData.value = {
      ...(analysisData.value || {}),
      trial_id: analysisTrial.value.id,
      plan_id: analysisTrial.value.plan_id,
      project_id: analysisTrial.value.project_id,
      status: 'pending',
      error_message: '',
    }
    ElMessage.success('AI 调参分析任务已提交')
  } finally {
    analysisSubmitting.value = false
  }
}

const showHybridPreview = async () => {
  if (!analysisTrial.value) return
  hybridPreviewLoading.value = true
  hybridPreviewDialogVisible.value = true
  try {
    const response = await api.trials.getHybridOptimizationPreview(analysisTrial.value.id)
    hybridPreviewData.value = response.data
  } catch (error: any) {
    hybridPreviewDialogVisible.value = false
    ElMessage.error(error?.response?.data?.detail || '混合优化预览加载失败')
  } finally {
    hybridPreviewLoading.value = false
  }
}

const startHybridOptimization = async () => {
  if (!analysisTrial.value) return
  hybridSubmitting.value = true
  try {
    const response = await api.trials.startHybridOptimization(analysisTrial.value.id)
    hybridPreviewData.value = response.data
    hybridPreviewDialogVisible.value = false
    analysisDialogVisible.value = false
    await loadPageData({ projectId: currentProjectId.value, taskId: response.data?.task_id ?? currentTaskId.value, syncRoute: false })
    if (response.data?.created_plan_id) {
      await selectPlan(response.data.created_plan_id)
    }
    ElMessage.success(`混合优化计划已启动：${response.data?.plan_name || response.data?.created_plan_id}`)
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '启动混合优化失败')
  } finally {
    hybridSubmitting.value = false
  }
}

const refreshTrainingPlans = async () => {
  if (!currentProjectId.value || !currentTaskId.value) return
  const response = await api.training_plans.getList({
    project_id: currentProjectId.value,
    task_id: currentTaskId.value,
    page_size: 100,
  })
  mergeListByKey(plans.value, response.data.items || [])
  if (activePlanId.value && !plans.value.some((plan) => plan.id === activePlanId.value)) {
    activePlanId.value = plans.value[0]?.id ?? null
  }
}

const refreshProjectTrainingDetail = async () => {
  if (!currentProjectId.value) return
  const projectId = currentProjectId.value
  const taskId = currentTaskId.value
  await Promise.all([
    refreshTrainingTasks(projectId),
    refreshProjectTrials(projectId),
    taskId ? loadTaskLeaderboard(taskId, { silent: true }) : Promise.resolve(),
    taskId ? loadProjectAutoTune(taskId, { silent: true }) : Promise.resolve(),
    taskId ? refreshTrainingPlans() : Promise.resolve(),
  ])
  if (activePlanId.value) {
    await loadTrials(activePlanId.value, { silent: true })
  }
  lastRefreshAt.value = new Date()
}

const refreshLiveData = async () => {
  if (!autoRefresh.value) return
  if (currentProjectId.value) {
    await refreshProjectTrainingDetail()
  } else if (route.path === '/training') {
    await loadTrainingProjectOverview({ silent: true })
  }
  if (logDrawerVisible.value && currentLogTrialId.value) {
    await fetchLog(currentLogTrialId.value)
  }
  if (analysisDialogVisible.value && analysisTrial.value?.id && ['pending', 'running'].includes(analysisData.value?.status || '')) {
    await fetchAnalysis(analysisTrial.value.id)
  }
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
}

watch(autoRefresh, (enabled) => {
  if (enabled) {
    startRefreshLoop()
    refreshLiveData().catch(() => undefined)
  } else {
    stopRefreshLoop()
  }
})

watch(trainingPlanPageSize, () => {
  trainingPlanPage.value = 1
})

watch(trainingPlanRows, (rows) => {
  if (trainingPlanPageSize.value === 'all') {
    trainingPlanPage.value = 1
    return
  }
  const maxPage = Math.max(1, Math.ceil(rows.length / Number(trainingPlanPageSize.value)))
  if (trainingPlanPage.value > maxPage) {
    trainingPlanPage.value = maxPage
  }
})

watch(() => planForm.strategy, (strategy) => {
  if (strategy === 'single' || strategy === 'glm_bayes_search') {
    planForm.max_parallel_trials = 1
  } else if (planForm.gpu_ids.length > 0) {
    planForm.max_parallel_trials = Math.min(planForm.max_parallel_trials || planForm.gpu_ids.length, planForm.gpu_ids.length)
  }
})

watch(() => planForm.training_mode, (mode) => {
  if (mode !== 'standard') {
    planForm.strategy = 'single'
    planForm.max_parallel_trials = 1
    planForm.max_trials = undefined
    planForm.max_duration_minutes = undefined
    searchRows.value = []
  }
  if (mode !== 'finetune') {
    planForm.init_source_type = 'base_model'
    planForm.init_source_trial_id = undefined
    planForm.freeze_mode = 'none'
    planForm.freeze_layers_text = ''
  }
  if (mode !== 'distill') {
    planForm.teacher_source_type = 'project_best'
    planForm.teacher_base_model_id = undefined
    planForm.teacher_trial_id = undefined
    Object.assign(planForm.distill_config, DISTILL_DEFAULTS)
  }
})

watch(() => planForm.gpu_ids, (gpuIds) => {
  if (planForm.strategy === 'glm_bayes_search') {
    planForm.max_parallel_trials = 1
  } else if (planForm.strategy !== 'single') {
    planForm.max_parallel_trials = Math.min(Math.max(planForm.max_parallel_trials || gpuIds.length || 1, 1), Math.max(gpuIds.length, 1))
  }
}, { deep: true })

watch(isYolo26, (enabled) => {
  if (!enabled) {
    advancedDialogVisible.value = false
    resetAdvancedConfig()
    searchRows.value = searchRows.value.filter((row) => BASIC_PARAMS.includes(row.key))
  }
})

watch(advancedDialogVisible, (visible) => {
  if (visible) {
    advancedEnabled.value = true
  }
})

watch(planConfigIsYolo26, (enabled) => {
  if (!enabled) {
    planConfigAdvancedDialogVisible.value = false
    planConfigAdvancedEnabled.value = false
    resetPlanConfigAdvancedConfig()
  }
})

watch(planConfigDialogVisible, (visible) => {
  if (!visible) {
    planConfigAdvancedDialogVisible.value = false
    planConfigSubmitting.value = false
    resetPlanConfigForm()
  }
})

watch(logDrawerVisible, (visible) => {
  if (!visible) {
    currentLogTrialId.value = null
    activeLogTrialStatus.value = ''
    activeLogUpdatedAt.value = ''
    activeLogTruncated.value = false
    activeLogFileSize.value = 0
    activeLogProgress.value = null
    activeLogProgressMessage.value = ''
    activeLogMetrics.value = {}
  }
})

watch(analysisDialogVisible, (visible) => {
  if (!visible) {
    analysisTrial.value = null
    analysisData.value = null
    analysisLoading.value = false
    analysisSubmitting.value = false
  }
})

watch(hybridPreviewDialogVisible, (visible) => {
  if (!visible) {
    hybridPreviewLoading.value = false
    hybridSubmitting.value = false
    hybridPreviewData.value = null
  }
})

watch(
  () => `${route.path}|${String(resolveProjectIdFromRoute(route) || '')}|${String(resolveTaskIdFromRoute(route) || '')}|${String(route.query.plan_id || '')}|${String(route.params.id || '')}`,
  async () => {
    const routeProjectId = resolveProjectIdFromRoute(route)
    const routeTaskId = resolveTaskIdFromRoute(route)
    const routePlanId = parseRouteNumber(route.query.plan_id) ?? parseRouteNumber(route.params.id)
    if (!routeProjectId && !routePlanId && route.path === '/training') {
      await loadPageData({ syncRoute: false })
      return
    }
    if (
      routeProjectId === currentProjectId.value
      && routeTaskId === currentTaskId.value
      && (!routePlanId || routePlanId === activePlanId.value)
    ) {
      return
    }
    await loadPageData({
      projectId: routeProjectId,
      taskId: routeTaskId,
      preferredPlanId: routePlanId,
      syncRoute: false,
    })
  },
)

watch(dialogVisible, (visible) => {
  if (!visible) {
    resetPlanForm(currentProjectId.value)
  }
})

watch(taskDialogVisible, (visible) => {
  if (!visible) {
    taskSubmitting.value = false
    resetTaskForm(currentProjectId.value)
  }
})

watch(projectAutoTuneDialogVisible, (visible) => {
  if (!visible) {
    projectAutoTuneSaving.value = false
    loadProjectAutoTuneForm(projectAutoTune.value)
  }
})

onMounted(async () => {
  await loadPageData({
    projectId: resolveProjectIdFromRoute(route),
    taskId: resolveTaskIdFromRoute(route),
    preferredPlanId: parseRouteNumber(route.query.plan_id) ?? parseRouteNumber(route.params.id),
  })
  startRefreshLoop()
})

onBeforeUnmount(() => {
  stopRefreshLoop()
})
</script>

<style scoped>
.training-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.header-actions {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-right: 12px;
}


.training-project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.training-project-card {
  position: relative;
  display: flex;
  min-height: 230px;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
  padding: 18px;
  overflow: hidden;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 22px;
  background:
    radial-gradient(circle at top right, rgba(21, 94, 239, 0.12), transparent 34%),
    linear-gradient(135deg, rgba(255, 255, 255, 0.96), rgba(248, 250, 252, 0.9));
  box-shadow: 0 18px 45px rgba(15, 23, 42, 0.08);
  color: inherit;
  cursor: pointer;
  text-align: left;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.training-project-card:hover {
  transform: translateY(-3px);
  border-color: rgba(21, 94, 239, 0.28);
  box-shadow: 0 24px 54px rgba(15, 23, 42, 0.12);
}

.training-project-card__header,
.training-project-card__footer {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.training-project-card__title {
  color: #0f172a;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.35;
}

.training-project-card__subtitle,
.training-project-card__footer {
  margin-top: 4px;
  color: #64748b;
  font-size: 13px;
}

.training-project-card__stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.training-project-stat {
  padding: 10px;
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.72);
}

.training-project-stat span {
  display: block;
  color: #64748b;
  font-size: 12px;
}

.training-project-stat strong {
  display: block;
  margin-top: 4px;
  color: #10233f;
  font-size: 18px;
  font-weight: 800;
}

.empty-training-projects {
  grid-column: 1 / -1;
  padding: 38px;
  border: 1px dashed rgba(100, 116, 139, 0.32);
  border-radius: 20px;
  color: #64748b;
  text-align: center;
}

.project-toolbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 14px;
  padding: 12px;
  border-radius: 16px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background:
    linear-gradient(135deg, rgba(248, 250, 252, 0.96), rgba(241, 245, 249, 0.9)),
    #f8fafc;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.06);
}

.project-toolbar__selectors {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex-wrap: wrap;
}

.project-toolbar__field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.project-toolbar__select {
  width: 240px;
}

.project-toolbar__controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.project-toolbar__label {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #64748b;
}

.project-toolbar__refresh {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding-left: 4px;
}

.auto-tune-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.auto-tune-channel-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.auto-tune-channel-card {
  display: flex;
  min-width: 0;
  flex-direction: column;
  gap: 14px;
  padding: 18px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 22px;
  background:
    radial-gradient(circle at 12% 0%, rgba(20, 184, 166, 0.14), transparent 36%),
    linear-gradient(145deg, rgba(255, 255, 255, 0.98), rgba(248, 250, 252, 0.88));
  box-shadow: 0 20px 48px rgba(15, 23, 42, 0.08);
}

.auto-tune-channel-card--distill {
  background:
    radial-gradient(circle at 88% 0%, rgba(245, 158, 11, 0.18), transparent 38%),
    linear-gradient(145deg, rgba(255, 251, 235, 0.9), rgba(255, 255, 255, 0.94));
}

.auto-tune-channel-card__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
}

.auto-tune-channel-card__head h4 {
  margin: 10px 0 4px;
  color: #0f172a;
  font-size: 18px;
}

.auto-tune-channel-card__head p {
  margin: 0;
  color: #64748b;
  font-size: 13px;
  line-height: 1.55;
}

.auto-tune-panel__header,
.auto-tune-panel__switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.auto-tune-panel__actions,
.auto-tune-meta,
.plan-name-cell {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.auto-tune-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
}

.auto-tune-stats--compact {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.auto-tune-decision-card {
  margin-top: 0;
  background: rgba(255, 255, 255, 0.72);
}

.auto-tune-summary {
  margin-top: 4px;
}

.monitor-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.monitor-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 18px;
  border-radius: 14px;
  background:
    linear-gradient(135deg, rgba(13, 148, 136, 0.12), rgba(15, 23, 42, 0.03)),
    #ffffff;
  border: 1px solid rgba(15, 23, 42, 0.08);
  box-shadow: 0 14px 32px rgba(15, 23, 42, 0.06);
}

.monitor-label {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #64748b;
}

.monitor-value {
  font-size: 20px;
  color: #0f172a;
}

.mt-16 {
  margin-top: 16px;
}

.leaderboard-caption {
  margin-bottom: 12px;
  color: #475569;
  font-size: 13px;
}

.leaderboard-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.leaderboard-toolbar__actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.progress-cell,
.trial-progress-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.training-plan-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  padding: 10px 12px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 14px;
  background:
    linear-gradient(135deg, rgba(248, 250, 252, 0.96), rgba(240, 253, 250, 0.82)),
    #ffffff;
}

.training-plan-toolbar__summary,
.training-plan-toolbar__controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.training-plan-toolbar__summary strong {
  color: #0f172a;
  font-size: 14px;
}

.training-plan-toolbar__summary span {
  color: #64748b;
  font-size: 13px;
}

.plans-table :deep(.el-table__cell) {
  padding: 7px 0;
}

.plans-table :deep(.cell) {
  padding: 0 8px;
}

.plan-title-cell,
.plan-meta-cell,
.plan-flow-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
  line-height: 1.45;
}

.plan-title-cell__main {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.dino-mini-tag {
  border-color: transparent;
  background: linear-gradient(135deg, #0f766e, #164e63);
}

.plan-title-cell strong {
  overflow: hidden;
  color: #0f172a;
  font-size: 13px;
  font-weight: 700;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.trial-subtitle {
  overflow: hidden;
  color: #475569;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.trial-subtitle.is-empty {
  color: #94a3b8;
}

.plan-meta-cell span,
.plan-flow-cell span {
  overflow: hidden;
  color: #64748b;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.plan-flow-cell strong {
  display: -webkit-box;
  overflow: hidden;
  color: #0f172a;
  font-size: 13px;
  font-weight: 700;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  word-break: break-word;
}

.plan-status-cell {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
}

.plan-result-cell {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 4px 8px;
  align-items: center;
}

.plan-result-cell span:first-child {
  grid-column: 1 / -1;
  color: #0f172a;
  font-size: 12px;
  font-weight: 700;
}

.plan-result-cell :deep(.el-progress) {
  min-width: 0;
}

.plan-result-cell .progress-text {
  min-width: auto;
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.training-row-message {
  grid-column: 1 / -1;
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.plan-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
  white-space: nowrap;
}

.plan-actions :deep(.el-button) {
  min-height: 24px;
  padding: 2px 4px;
}

.plan-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.plan-actions__dropdown-trigger {
  display: inline-flex;
}

.danger-dropdown-item {
  color: #b91c1c;
}

.training-plan-pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

.trial-oom-cell {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.trial-actions {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-wrap: nowrap;
  white-space: nowrap;
}

.trial-actions :deep(.el-button + .el-button) {
  margin-left: 0;
}

.progress-text {
  min-width: 48px;
  color: #475569;
  font-size: 13px;
}

.trial-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  color: #475569;
}

.trial-title {
  font-weight: 600;
  color: #0f172a;
}

.trial-meta {
  font-size: 13px;
}

@media (max-width: 768px) {
  .training-plan-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .training-plan-toolbar__controls {
    width: 100%;
    justify-content: space-between;
  }

  .dino-config-grid {
    grid-template-columns: 1fr;
  }
}

.error-text {
  color: #b91c1c;
}

.hint-text {
  color: #475569;
  font-size: 13px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.param-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  width: 100%;
}

.param-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px;
  border-radius: 12px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(248, 250, 252, 0.72);
}

.param-card__label {
  font-size: 13px;
  font-weight: 600;
  color: #0f172a;
}

.param-card__hint {
  font-size: 12px;
  line-height: 1.5;
  color: #64748b;
}

.mb-16 {
  margin-bottom: 16px;
}

.advanced-box,
.search-box,
.dino-strategy-card {
  margin-top: 16px;
  padding: 16px;
  border-radius: 14px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(248, 250, 252, 0.8);
}

.dino-strategy-card {
  position: relative;
  overflow: hidden;
  border-color: rgba(13, 148, 136, 0.22);
  background:
    radial-gradient(circle at 8% 10%, rgba(20, 184, 166, 0.2), transparent 28%),
    linear-gradient(135deg, rgba(236, 253, 245, 0.94), rgba(248, 250, 252, 0.98));
}

.dino-strategy-card::after {
  position: absolute;
  right: -36px;
  bottom: -48px;
  width: 160px;
  height: 160px;
  border: 1px solid rgba(13, 148, 136, 0.18);
  border-radius: 999px;
  content: '';
}

.dino-strategy-card__header,
.dino-strategy-card__signal {
  position: relative;
  z-index: 1;
}

.dino-strategy-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.dino-strategy-card__header strong {
  color: #0f172a;
  font-size: 15px;
}

.dino-strategy-card__signal {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.dino-strategy-card__signal span {
  padding: 5px 9px;
  border: 1px solid rgba(15, 118, 110, 0.14);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: #0f766e;
  font-size: 12px;
  font-weight: 700;
}

.dino-config-grid {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.dino-strategy-card__alert {
  position: relative;
  z-index: 1;
  margin-top: 12px;
}

.distill-flow-card {
  margin-bottom: 16px;
  padding: 16px;
  border: 1px solid rgba(180, 83, 9, 0.22);
  border-radius: 16px;
  background:
    radial-gradient(circle at top left, rgba(245, 158, 11, 0.16), transparent 34%),
    linear-gradient(135deg, rgba(255, 251, 235, 0.92), rgba(255, 255, 255, 0.96));
}

.distill-flow-card__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.distill-flow {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr) minmax(0, 1fr);
  gap: 10px;
  align-items: stretch;
}

.distill-flow__node {
  display: flex;
  min-height: 104px;
  flex-direction: column;
  justify-content: space-between;
  gap: 8px;
  padding: 14px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.84);
  box-shadow: 0 12px 28px rgba(120, 53, 15, 0.08);
}

.distill-flow__node span,
.distill-flow__node small {
  color: #64748b;
  font-size: 12px;
}

.distill-flow__node strong {
  color: #0f172a;
  font-size: 14px;
  line-height: 1.45;
}

.distill-flow__node--dataset {
  border-color: rgba(13, 148, 136, 0.18);
  background: rgba(240, 253, 250, 0.78);
}

.distill-flow__arrow {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #b45309;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}

.distill-flow-card__alert {
  margin-top: 12px;
}

.advanced-head,
.search-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.advanced-actions,
.config-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.config-meta {
  margin-bottom: 16px;
}

.search-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
}

.search-cell {
  width: 140px;
}

.search-cell-wide {
  width: 280px;
}

.advanced-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  max-height: 60vh;
  overflow: auto;
}

.advanced-item {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.log-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  color: #475569;
  flex-wrap: wrap;
}

.log-progress-panel {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
  padding: 12px;
  border: 1px solid rgba(37, 99, 235, 0.18);
  border-radius: 12px;
  background:
    linear-gradient(135deg, rgba(219, 234, 254, 0.9), rgba(240, 253, 250, 0.78)),
    #ffffff;
}

.log-progress-panel__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: #0f172a;
}

.log-progress-panel__header span {
  color: #2563eb;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.log-progress-panel__metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.log-progress-panel__metrics div {
  min-width: 0;
  padding: 8px 10px;
  border: 1px solid rgba(37, 99, 235, 0.12);
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.72);
}

.log-progress-panel__metrics span {
  display: block;
  color: #64748b;
  font-size: 12px;
}

.log-progress-panel__metrics strong {
  display: block;
  margin-top: 2px;
  color: #0f172a;
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}

.log-output {
  white-space: pre;
  word-break: normal;
  background: #0b1220;
  color: #dbeafe;
  padding: 16px;
  border-radius: 8px;
  min-height: 320px;
  max-height: calc(100vh - 180px);
  overflow: auto;
}

@media (max-width: 720px) {
  .log-progress-panel__metrics {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.analysis-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.analysis-body {
  min-height: 160px;
}

.analysis-section + .analysis-section {
  margin-top: 18px;
}

.analysis-section h4 {
  margin: 0 0 8px;
  font-size: 15px;
}

.analysis-section p {
  margin: 0;
  line-height: 1.7;
}

.analysis-recommendations {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.analysis-compare-table {
  width: 100%;
}

.analysis-compare__current {
  color: #475569;
}

.analysis-compare__next {
  color: #0f766e;
}

.search-space-preview {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.analysis-card {
  padding: 12px 14px;
  border-radius: 12px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(248, 250, 252, 0.9);
}

.analysis-card strong {
  display: block;
  margin-bottom: 6px;
}

.analysis-card p {
  margin: 8px 0;
}

.next-config-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.analysis-list {
  margin: 0;
  padding-left: 18px;
  color: #475569;
}

:deep(.is-active-plan-row) {
  cursor: pointer;
  --el-table-tr-bg-color: rgba(13, 148, 136, 0.08);
}

:deep(.el-table__body tr:hover.is-active-plan-row > td.el-table__cell) {
  background-color: rgba(13, 148, 136, 0.12) !important;
}

:deep(.project-leaderboard-table .el-table__body tr) {
  cursor: pointer;
}

@media (max-width: 900px) {
  .form-grid,
  .param-grid,
  .advanced-grid,
  .analysis-recommendations,
  .search-space-preview {
    grid-template-columns: 1fr;
  }

  .project-toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .project-toolbar__selectors {
    align-items: stretch;
  }

  .project-toolbar__field,
  .project-toolbar__select {
    width: 100%;
  }

  .project-toolbar__controls {
    justify-content: flex-start;
  }

  .auto-tune-panel__header,
  .auto-tune-panel__switch {
    flex-direction: column;
    align-items: stretch;
  }

  .auto-tune-channel-grid,
  .auto-tune-stats--compact {
    grid-template-columns: 1fr;
  }

  .auto-tune-channel-card__head {
    flex-direction: column;
  }

  .search-row {
    flex-wrap: wrap;
  }

  .distill-flow {
    grid-template-columns: 1fr;
  }

  .distill-flow__arrow {
    justify-content: flex-start;
  }
}
</style>
