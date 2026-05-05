<template>
  <div class="evaluation-center-view">
    <PageHeader
      title="模型测试"
      subtitle="对已注册模型执行批量评测、单图试用和评分"
      description="这里默认处理注册后的模型测试工作；如果从训练页带着对比参数进入，也可以继续完成 Trial 实验对比和 AI 优化分析。"
    >
      <template #actions>
        <div class="page-actions">
          <el-tag effect="dark" :type="hasRealtimeJobs ? 'warning' : 'info'">
            {{ hasRealtimeJobs ? '存在运行中的测试或评分任务，页面自动刷新' : '当前无运行中的测试或评分任务' }}
          </el-tag>
          <el-button :disabled="!projectId" @click="openTraining">返回训练管理</el-button>
          <el-button :disabled="!projectId || !currentTaskId" @click="openTrainingReport">训练报告</el-button>
          <el-button :disabled="!projectId" @click="openModelsCenter">{{ hasRegisteredModels ? '模型中心' : '先注册模型' }}</el-button>
        </div>
      </template>
    </PageHeader>

    <SectionPanel title="当前上下文" :loading="projectsLoading || contextLoading">
      <div class="context-grid">
        <el-form-item label="项目" class="context-grid__item">
          <el-select
            v-model="projectId"
            filterable
            placeholder="选择项目"
            style="width: 100%"
            :disabled="projectSelectionLocked"
            @change="handleProjectChange"
          >
            <el-option v-for="project in projects" :key="project.id" :label="project.name" :value="project.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务" class="context-grid__item">
          <el-select
            v-model="currentTaskId"
            clearable
            filterable
            placeholder="选择任务"
            style="width: 100%"
            :disabled="trainingTasks.length === 0"
            @change="handleTaskChange"
          >
            <el-option v-for="task in trainingTasks" :key="task.id" :label="task.name" :value="task.id" />
          </el-select>
        </el-form-item>
        <div class="context-card">
          <span class="context-card__label">数据集</span>
          <strong class="context-card__value">{{ datasets.length }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">已注册模型</span>
          <strong class="context-card__value">{{ models.length }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">测试历史</span>
          <strong class="context-card__value">{{ testTasks.length }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">运行中评分</span>
          <strong class="context-card__value">{{ activeScoreCount }}</strong>
        </div>
      </div>
      <div class="context-hints">
        <el-tag effect="plain">结构: 项目 > 任务 > 评估</el-tag>
        <el-tag effect="plain" type="success">前提: 批量评测 / 单图试用 / 评分仅对已注册模型开放</el-tag>
        <el-tag effect="plain" type="info">训练阶段的 Trial 对比可直接继续使用</el-tag>
      </div>
    </SectionPanel>

    <SectionPanel v-if="showRegistrationGate" title="当前阶段建议先注册模型">
      <div class="gate-panel">
        <div>
          <strong class="gate-panel__title">当前项目还没有已注册模型</strong>
          <p class="gate-panel__text">
            批量评测、单图试用和模型评分依赖已注册模型版本。建议先到模型中心完成模型注册，再回到这里做测试。
            训练阶段如果只想比较 Trial 结果，可以继续使用下方“实验对比”页签。
          </p>
        </div>
        <div class="gate-panel__actions">
          <el-button type="primary" @click="openModelsCenter">前往模型中心注册</el-button>
          <el-button :disabled="!currentTaskId" @click="switchToComparison">继续做实验对比</el-button>
        </div>
      </div>
    </SectionPanel>

    <el-tabs v-model="activeTab" class="mt-16" @tab-change="handleTopTabChange">
      <el-tab-pane label="模型测试" name="testing" :disabled="!hasRegisteredModels">
        <el-tabs v-model="testingTab" @tab-change="handleTestingTabChange">
          <el-tab-pane label="批量评测" name="batch">
            <SectionPanel title="新建评测任务">
              <div class="editor-grid">
                <el-form-item label="数据集" class="editor-grid__item">
                  <el-select
                    v-model="selectedDatasetId"
                    filterable
                    placeholder="选择数据集"
                    style="width: 100%"
                    @change="handleDatasetChange"
                  >
                    <el-option v-for="dataset in datasets" :key="dataset.id" :label="dataset.name" :value="dataset.id" />
                  </el-select>
                </el-form-item>
                <el-form-item label="版本" class="editor-grid__item">
                  <el-select
                    v-model="selectedVersionId"
                    filterable
                    placeholder="选择版本"
                    style="width: 100%"
                    @change="handleVersionChange"
                  >
                    <el-option
                      v-for="version in versionOptions"
                      :key="version.id"
                      :label="`${version.version} · train ${version.train_images} / val ${version.val_images} / test ${version.test_images}`"
                      :value="version.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="评测 split" class="editor-grid__item">
                  <el-segmented v-model="evaluationSplit" :options="splitOptions" />
                </el-form-item>
                <el-form-item label="任务名" class="editor-grid__item editor-grid__item--wide">
                  <el-input v-model="testTaskName" placeholder="例如：安全帽-test-benchmark-20260419" />
                </el-form-item>
                <el-form-item label="模型" class="editor-grid__item editor-grid__item--full">
                  <el-select
                    v-model="selectedModelIds"
                    multiple
                    filterable
                    collapse-tags
                    collapse-tags-tooltip
                    placeholder="选择一个或多个已注册模型"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="model in models"
                      :key="model.id"
                      :label="`${model.name} / ${model.version} / Trial ${model.trial_id || '-'}`"
                      :value="model.id"
                    />
                  </el-select>
                </el-form-item>
              </div>

              <div v-if="selectedVersion" class="result-summary">
                <el-tag effect="plain">train: {{ selectedVersion.train_images }}</el-tag>
                <el-tag effect="plain">val: {{ selectedVersion.val_images }}</el-tag>
                <el-tag effect="plain">test: {{ selectedVersion.test_images }}</el-tag>
                <el-tag v-if="!selectedVersion.test_images" type="warning" effect="plain">当前版本没有 test split，将使用 val</el-tag>
              </div>

              <div class="action-row">
                <el-button
                  type="primary"
                  :loading="creatingTestTask"
                  :disabled="!canCreateTestTask"
                  @click="createBatchTask"
                >
                  启动评测
                </el-button>
              </div>
            </SectionPanel>

            <el-row :gutter="16" class="mt-16">
              <el-col :xs="24" :xl="11">
                <SectionPanel title="评测历史" :loading="testTasksLoading">
                  <el-table :data="testTasks" empty-text="当前项目暂无模型评测任务" @row-click="selectTestTask">
                    <el-table-column prop="name" label="任务名" min-width="180" show-overflow-tooltip />
                    <el-table-column prop="evaluation_split" label="split" width="90" />
                    <el-table-column label="状态" width="110">
                      <template #default="{ row }">
                        <el-tag :type="taskStatusTagType(row)" effect="plain">{{ taskStatusText(row) }}</el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column label="模型数" width="90">
                      <template #default="{ row }">{{ row.summary_json?.model_count || row.selected_model_registration_ids?.length || 0 }}</template>
                    </el-table-column>
                    <el-table-column label="完成/失败" min-width="120">
                      <template #default="{ row }">{{ row.summary_json?.completed_count || 0 }} / {{ row.summary_json?.failed_count || 0 }}</template>
                    </el-table-column>
                    <el-table-column label="创建时间" min-width="160">
                      <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
                    </el-table-column>
                  </el-table>
                </SectionPanel>
              </el-col>

              <el-col :xs="24" :xl="13">
                <SectionPanel :title="selectedTestTask ? `结果详情 · ${selectedTestTask.name}` : '结果详情'" :loading="testResultsLoading">
                  <template v-if="selectedTestTask">
                    <div class="result-summary">
                      <el-tag effect="plain">split: {{ selectedTestTask.evaluation_split }}</el-tag>
                      <el-tag effect="plain">状态: {{ taskStatusText(selectedTestTask) }}</el-tag>
                      <el-tag effect="plain">completed: {{ selectedTestTask.summary_json?.completed_count || 0 }}</el-tag>
                      <el-tag effect="plain">failed: {{ selectedTestTask.summary_json?.failed_count || 0 }}</el-tag>
                      <el-tag v-if="selectedTestTask.summary_json?.allocated_gpu_id !== null && selectedTestTask.summary_json?.allocated_gpu_id !== undefined" effect="plain">
                        GPU: {{ selectedTestTask.summary_json?.allocated_gpu_id }}
                      </el-tag>
                    </div>
                    <div v-if="selectedTaskPrimaryError" class="task-error-panel mt-16">
                      <div class="task-error-panel__header">
                        <div class="task-error-panel__content">
                          <strong class="task-error-panel__title">
                            {{ selectedTaskHasPartialFailures ? '该评测任务已完成，但部分模型失败' : '该评测任务执行失败' }}
                          </strong>
                          <p class="task-error-panel__message">{{ summarizeError(selectedTaskPrimaryError) }}</p>
                        </div>
                        <div class="task-error-panel__actions">
                          <el-button text type="danger" @click="openTaskErrorDetail">查看完整错误</el-button>
                        </div>
                      </div>
                      <div v-if="taskFailedModels.length" class="task-error-panel__tags">
                        <el-tag
                          v-for="item in taskFailedModels"
                          :key="`failed-model-${item.model_registration_id}-${item.model_version || ''}`"
                          type="danger"
                          effect="plain"
                        >
                          {{ formatFailedModelLabel(item) }}
                        </el-tag>
                      </div>
                    </div>
                    <el-table :data="testResults" empty-text="该任务暂无结果">
                      <el-table-column prop="model_name" label="模型" min-width="150" />
                      <el-table-column prop="model_version" label="版本" width="120" />
                      <el-table-column prop="trial_id" label="Trial" width="100" />
                      <el-table-column label="状态" width="100">
                        <template #default="{ row }">
                          <el-tag :type="statusTagType(row.status)" effect="plain">{{ row.status }}</el-tag>
                        </template>
                      </el-table-column>
                      <el-table-column label="mAP50" width="100">
                        <template #default="{ row }">{{ formatMetric(metricValue(row.metrics_json, ['map50', 'metrics/mAP50(B)'])) }}</template>
                      </el-table-column>
                      <el-table-column label="mAP50-95" width="110">
                        <template #default="{ row }">{{ formatMetric(metricValue(row.metrics_json, ['map50_95', 'metrics/mAP50-95(B)'])) }}</template>
                      </el-table-column>
                      <el-table-column label="Precision" width="100">
                        <template #default="{ row }">{{ formatMetric(metricValue(row.metrics_json, ['precision', 'metrics/precision(B)'])) }}</template>
                      </el-table-column>
                      <el-table-column label="Recall" width="100">
                        <template #default="{ row }">{{ formatMetric(metricValue(row.metrics_json, ['recall', 'metrics/recall(B)'])) }}</template>
                      </el-table-column>
                      <el-table-column label="耗时(s)" width="100">
                        <template #default="{ row }">{{ formatMetric(row.runtime_json?.duration_sec) }}</template>
                      </el-table-column>
                      <el-table-column label="错误信息" min-width="220" show-overflow-tooltip>
                        <template #default="{ row }">
                          <div v-if="row.error_message" class="error-cell">
                            <span class="error-cell__text">{{ summarizeError(row.error_message) }}</span>
                            <el-button text type="danger" @click.stop="openResultErrorDetail(row)">查看错误</el-button>
                          </div>
                          <span v-else>-</span>
                        </template>
                      </el-table-column>
                    </el-table>
                  </template>
                  <div v-else class="empty-state">从左侧选择一个评测任务后，这里展示多模型测试结果。</div>
                </SectionPanel>
              </el-col>
            </el-row>
          </el-tab-pane>

          <el-tab-pane label="单图试用" name="single">
            <SectionPanel title="上传单张图像并多模型对比">
              <div class="editor-grid">
                <el-form-item label="模型" class="editor-grid__item editor-grid__item--full">
                  <el-select
                    v-model="singleImageModelIds"
                    multiple
                    filterable
                    collapse-tags
                    collapse-tags-tooltip
                    placeholder="选择要试用的模型"
                    style="width: 100%"
                  >
                    <el-option
                      v-for="model in models"
                      :key="model.id"
                      :label="`${model.name} / ${model.version}`"
                      :value="model.id"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item label="置信度阈值" class="editor-grid__item">
                  <el-input-number v-model="singleImageForm.confidence" :min="0.01" :max="0.99" :step="0.01" style="width: 100%" />
                </el-form-item>
                <el-form-item label="IoU 阈值" class="editor-grid__item">
                  <el-input-number v-model="singleImageForm.iou" :min="0.1" :max="0.99" :step="0.01" style="width: 100%" />
                </el-form-item>
                <el-form-item label="图像尺寸" class="editor-grid__item">
                  <el-input-number v-model="singleImageForm.imgsz" :min="320" :max="2048" :step="32" style="width: 100%" />
                </el-form-item>
                <el-form-item label="测试图片" class="editor-grid__item editor-grid__item--full">
                  <el-upload
                    drag
                    :auto-upload="false"
                    :limit="1"
                    :show-file-list="true"
                    :on-change="handleSingleImageChange"
                    :on-remove="handleSingleImageRemove"
                  >
                    <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
                    <div class="el-upload__text">拖拽图片到这里，或 <em>点击选择</em></div>
                    <template #tip>
                      <div class="el-upload__tip">支持 jpg / jpeg / png / bmp / webp。返回各模型检测框和类别结果。</div>
                    </template>
                  </el-upload>
                </el-form-item>
              </div>
              <div class="action-row">
                <el-button
                  type="primary"
                  :loading="singleImageRunning"
                  :disabled="!canRunSingleImage"
                  @click="runSingleImageInference"
                >
                  开始试用
                </el-button>
              </div>
            </SectionPanel>

            <SectionPanel title="单图结果" class="mt-16" :loading="singleImageRunning">
              <div v-if="singleImageResults.length" class="inference-grid">
                <div v-for="item in singleImageResults" :key="item.model_registration_id" class="inference-card">
                  <div class="inference-card__header">
                    <div>
                      <strong>{{ item.model_name }}</strong>
                      <div class="inference-card__sub">{{ item.model_version }}</div>
                    </div>
                    <el-tag :type="statusTagType(item.status)" effect="plain">{{ item.status }}</el-tag>
                  </div>
                  <img
                    v-if="item.annotated_image_base64"
                    class="inference-card__image"
                    :src="`data:image/jpeg;base64,${item.annotated_image_base64}`"
                    :alt="item.model_name"
                  />
                  <div v-else class="inference-card__empty">没有可展示的识别结果</div>
                  <div class="inference-card__meta">
                    <span>耗时 {{ formatMetric(item.runtime_json?.duration_sec) }} s</span>
                    <span>检测数 {{ item.detections?.length || 0 }}</span>
                  </div>
                  <el-alert
                    v-if="item.error_message"
                    class="mt-12"
                    :title="item.error_message"
                    type="warning"
                    :closable="false"
                    show-icon
                  />
                  <el-table v-else :data="item.detections || []" size="small" max-height="240" empty-text="未检出目标">
                    <el-table-column prop="class_name" label="类别" min-width="120" />
                    <el-table-column label="置信度" width="100">
                      <template #default="{ row }">{{ formatMetric(row.confidence) }}</template>
                    </el-table-column>
                    <el-table-column label="框坐标" min-width="220">
                      <template #default="{ row }">{{ formatCoords(row.xyxy) }}</template>
                    </el-table-column>
                  </el-table>
                </div>
              </div>
              <div v-else class="empty-state">上传一张图片并选择多个模型后，这里会并排展示识别结果。</div>
            </SectionPanel>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>

      <el-tab-pane label="模型评分" name="scoring" :disabled="!hasRegisteredModels">
        <SectionPanel title="评分结果" :loading="contextLoading">
          <div class="context-hints">
            <el-tag effect="plain">评分范围: 当前项目已注册模型</el-tag>
            <el-tag v-if="hasActiveScores" effect="plain" type="warning">存在运行中的评分任务，列表会自动刷新</el-tag>
          </div>
          <el-table :data="scoredModels" empty-text="当前项目暂无已注册模型">
            <el-table-column type="index" width="60" label="#" />
            <el-table-column prop="name" label="模型" min-width="180" />
            <el-table-column prop="version" label="版本" width="110" />
            <el-table-column prop="trial_id" label="Trial" width="100" />
            <el-table-column prop="status" label="模型状态" width="110" />
            <el-table-column label="评分状态" width="120">
              <template #default="{ row }">{{ scoreStatusLabel(row.latest_score_summary?.status) }}</template>
            </el-table-column>
            <el-table-column label="精度分" width="100">
              <template #default="{ row }">{{ formatScore(row.latest_score_summary?.accuracy_score) }}</template>
            </el-table-column>
            <el-table-column label="工程分" width="100">
              <template #default="{ row }">{{ formatScore(row.latest_score_summary?.engineering_score) }}</template>
            </el-table-column>
            <el-table-column label="综合分" width="100">
              <template #default="{ row }">{{ formatScore(row.latest_score_summary?.total_score) }}</template>
            </el-table-column>
            <el-table-column label="mAP50" width="100">
              <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
            </el-table-column>
            <el-table-column label="Precision" width="100">
              <template #default="{ row }">{{ formatMetric(row.precision) }}</template>
            </el-table-column>
            <el-table-column label="Recall" width="100">
              <template #default="{ row }">{{ formatMetric(row.recall) }}</template>
            </el-table-column>
            <el-table-column label="最近评分时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.latest_score_summary?.updated_at || row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="220" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" :disabled="!row.latest_score_summary" @click="openScoreDetail(row)">
                  查看评分
                </el-button>
                <el-button text type="success" :loading="scoreSubmittingId === row.id" @click="runScore(row)">
                  {{ row.latest_score_summary ? '重新评分' : '发起评分' }}
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-tab-pane>

      <el-tab-pane label="实验对比" name="comparison">
        <SectionPanel title="对比范围">
          <div class="toolbar-grid">
            <el-form-item label="对比模式" class="toolbar-item">
              <el-segmented v-model="compareMode" :options="compareModeOptions" block @change="handleCompareModeChange" />
            </el-form-item>
            <el-form-item v-if="compareMode === 'project_tasks'" label="任务代表 Trial" class="toolbar-item">
              <el-select v-model="selectionMode" style="width: 100%" @change="handleSelectionModeChange">
                <el-option label="最佳 completed Trial" value="best_trial" />
                <el-option label="最近一次 completed Trial" value="latest_completed" />
              </el-select>
            </el-form-item>
          </div>
          <div class="context-hints">
            <el-tag effect="plain">最多可同时对比 5 项</el-tag>
            <el-tag effect="plain" type="info">默认只展示 completed 结果</el-tag>
          </div>
        </SectionPanel>

        <SectionPanel title="候选项" class="mt-16" :loading="comparisonCandidatesLoading">
          <div class="candidate-toolbar">
            <div class="hint-text">
              {{ compareMode === 'task_trials' ? '请选择同一任务下的 Trial 进行对比。' : '请选择同一项目下的训练任务进行对比。' }}
            </div>
            <div class="candidate-toolbar__actions">
              <el-button :disabled="selectedKeys.length === 0" @click="clearComparisonSelection">清空选择</el-button>
              <el-button type="primary" :disabled="selectedKeys.length === 0" :loading="comparisonLoading" @click="runComparison">
                开始对比
              </el-button>
            </div>
          </div>

          <el-table :data="comparisonCandidateRows" row-key="selection_key" empty-text="当前范围内暂无可对比数据">
            <el-table-column label="" width="72">
              <template #default="{ row }">
                <el-checkbox
                  :model-value="selectedKeys.includes(String(row.selection_key))"
                  :disabled="isSelectionDisabled(row)"
                  @change="toggleSelection(row)"
                />
              </template>
            </el-table-column>
            <el-table-column v-if="compareMode === 'task_trials'" prop="plan_name" label="训练计划" min-width="180" show-overflow-tooltip />
            <el-table-column v-else prop="task_name" label="训练任务" min-width="180" show-overflow-tooltip />
            <el-table-column v-if="compareMode === 'task_trials'" prop="exp_no" label="Trial" min-width="110" />
            <el-table-column v-else prop="plan_name" label="代表计划" min-width="180" show-overflow-tooltip />
            <el-table-column v-if="compareMode === 'project_tasks'" prop="exp_no" label="代表 Trial" min-width="110" />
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

            <div v-if="compareMode === 'task_trials'" class="analysis-section mt-16">
              <div class="candidate-toolbar">
                <div>
                  <h4 class="section-title">AI 参数对比与优化训练</h4>
                  <div class="hint-text">基于单个已完成 Trial 的 AI 调参建议，查看参数差异并直接启动优化训练。</div>
                </div>
                <div class="candidate-toolbar__actions">
                  <el-button :loading="analysisSubmitting" :disabled="!canRequestAnalysis" @click="requestAnalysis">
                    {{ analysisData?.status && analysisData.status !== 'not_started' ? '重新分析' : '生成建议' }}
                  </el-button>
                  <el-button type="primary" :loading="hybridSubmitting" :disabled="!canStartHybridOptimization" @click="showHybridPreview">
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
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="scoreDetailVisible" title="模型评分详情" width="860px" append-to-body>
      <div v-loading="scoreDetailLoading" class="detail-wrap">
        <template v-if="scoreDetailData">
          <div class="summary-grid">
            <div class="summary-card">
              <span class="summary-card__label">模型</span>
              <strong class="summary-card__value">{{ scoreDetailData.model_name }} / {{ scoreDetailData.model_version }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">评分状态</span>
              <strong class="summary-card__value">{{ scoreStatusLabel(scoreDetailData.status) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">精度分</span>
              <strong class="summary-card__value">{{ formatScore(scoreDetailData.accuracy_score) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">工程分</span>
              <strong class="summary-card__value">{{ formatScore(scoreDetailData.engineering_score) }}</strong>
            </div>
            <div class="summary-card">
              <span class="summary-card__label">综合分</span>
              <strong class="summary-card__value">{{ formatScore(scoreDetailData.total_score) }}</strong>
            </div>
          </div>

          <el-alert
            v-if="scoreDetailData.error_message"
            class="mt-16"
            :title="scoreDetailData.error_message"
            type="warning"
            :closable="false"
            show-icon
          />

          <SectionPanel title="评分权重" class="mt-16">
            <div class="next-config-grid">
              <el-tag effect="plain">精度组 = {{ scoreDetailData.weights?.groups?.accuracy ?? 70 }}</el-tag>
              <el-tag effect="plain">工程组 = {{ scoreDetailData.weights?.groups?.engineering ?? 30 }}</el-tag>
              <el-tag effect="plain">mAP50 = {{ scoreDetailData.weights?.accuracy?.map50 ?? 25 }}</el-tag>
              <el-tag effect="plain">mAP50-95 = {{ scoreDetailData.weights?.accuracy?.map50_95 ?? 25 }}</el-tag>
              <el-tag effect="plain">Precision = {{ scoreDetailData.weights?.accuracy?.precision ?? 10 }}</el-tag>
              <el-tag effect="plain">Recall = {{ scoreDetailData.weights?.accuracy?.recall ?? 10 }}</el-tag>
            </div>
          </SectionPanel>

          <SectionPanel title="精度快照" class="mt-16">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="mAP50">{{ formatMetric(scoreDetailData.metrics_snapshot?.map50) }}</el-descriptions-item>
              <el-descriptions-item label="mAP50-95">{{ formatMetric(scoreDetailData.metrics_snapshot?.map50_95) }}</el-descriptions-item>
              <el-descriptions-item label="Precision">{{ formatMetric(scoreDetailData.metrics_snapshot?.precision) }}</el-descriptions-item>
              <el-descriptions-item label="Recall">{{ formatMetric(scoreDetailData.metrics_snapshot?.recall) }}</el-descriptions-item>
              <el-descriptions-item label="缺失字段" :span="2">
                {{ (scoreDetailData.metrics_snapshot?.missing_fields || []).join(', ') || '-' }}
              </el-descriptions-item>
            </el-descriptions>
          </SectionPanel>

          <SectionPanel title="工程性快照" class="mt-16">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="基准模式">{{ scoreDetailData.benchmark_snapshot?.measurement_mode || '-' }}</el-descriptions-item>
              <el-descriptions-item label="GPU">{{ scoreDetailData.benchmark_snapshot?.gpu_name || '-' }}</el-descriptions-item>
              <el-descriptions-item label="输入尺寸">{{ scoreDetailData.benchmark_snapshot?.input_size || '-' }}</el-descriptions-item>
              <el-descriptions-item label="Batch">{{ scoreDetailData.benchmark_snapshot?.batch_size || '-' }}</el-descriptions-item>
              <el-descriptions-item label="模型大小(MB)">{{ formatMetric(scoreDetailData.benchmark_snapshot?.model_size_mb) }}</el-descriptions-item>
              <el-descriptions-item label="推理时延(ms)">{{ formatMetric(scoreDetailData.benchmark_snapshot?.latency_ms) }}</el-descriptions-item>
              <el-descriptions-item label="吞吐(FPS)">{{ formatMetric(scoreDetailData.benchmark_snapshot?.throughput_fps) }}</el-descriptions-item>
              <el-descriptions-item label="峰值显存(MB)">{{ formatMetric(scoreDetailData.benchmark_snapshot?.peak_memory_mb) }}</el-descriptions-item>
            </el-descriptions>
          </SectionPanel>
        </template>
      </div>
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
            <div class="analysis-recommendations">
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

    <el-dialog
      v-model="testErrorDetailVisible"
      :title="testErrorDetailTitle"
      width="900px"
      append-to-body
    >
      <div class="error-detail">
        <pre class="error-detail__content">{{ testErrorDetailContent || '暂无错误详情' }}</pre>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import type { UploadFile } from 'element-plus'

import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import { formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'
import { buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute, resolveTaskIdFromRoute } from '@/utils/projectRoutes'

type TopTab = 'testing' | 'scoring' | 'comparison'
type TestingTab = 'batch' | 'single'
type CompareMode = 'task_trials' | 'project_tasks'
type SelectionMode = 'best_trial' | 'latest_completed'

const route = useRoute()
const router = useRouter()

const compareModeOptions = [
  { label: '任务内 Trial 对比', value: 'task_trials' },
  { label: '项目内任务对比', value: 'project_tasks' },
]

const projectsLoading = ref(false)
const contextLoading = ref(false)
const testTasksLoading = ref(false)
const testResultsLoading = ref(false)
const comparisonCandidatesLoading = ref(false)
const comparisonLoading = ref(false)
const analysisLoading = ref(false)
const analysisSubmitting = ref(false)
const creatingTestTask = ref(false)
const singleImageRunning = ref(false)
const scoreDetailLoading = ref(false)
const scoreSubmittingId = ref<number | null>(null)
const hybridPreviewDialogVisible = ref(false)
const hybridPreviewLoading = ref(false)
const hybridSubmitting = ref(false)
const testErrorDetailVisible = ref(false)
const testErrorDetailTitle = ref('错误详情')
const testErrorDetailContent = ref('')
const initialized = ref(false)
let pollingInFlight = false

const activeTab = ref<TopTab>('testing')
const testingTab = ref<TestingTab>('batch')
const compareMode = ref<CompareMode>('task_trials')
const selectionMode = ref<SelectionMode>('best_trial')

const projects = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const datasets = ref<any[]>([])
const models = ref<any[]>([])
const testTasks = ref<any[]>([])
const testResults = ref<any[]>([])
const comparisonCandidateRows = ref<any[]>([])
const comparisonData = ref<any | null>(null)
const analysisData = ref<any | null>(null)
const hybridPreviewData = ref<any | null>(null)
const scoreDetailVisible = ref(false)
const scoreDetailData = ref<any | null>(null)

const projectId = ref<number | undefined>()
const currentTaskId = ref<number | undefined>()
const selectedTestTask = ref<any | null>(null)

const selectedDatasetId = ref<number | undefined>()
const selectedVersionId = ref<number | undefined>()
const evaluationSplit = ref<'test' | 'val'>('test')
const testTaskName = ref('')
const selectedModelIds = ref<number[]>([])

const singleImageModelIds = ref<number[]>([])
const singleImageFile = ref<File | null>(null)
const singleImageResults = ref<any[]>([])
const singleImageForm = ref({
  confidence: 0.25,
  iou: 0.7,
  imgsz: 640,
})

const selectedKeys = ref<string[]>([])
const datasetVersionsMap = ref<Record<number, any[]>>({})
let pollTimer: number | null = null
const projectSelectionLocked = computed(() => isProjectWorkspaceRoute(route) && Boolean(resolveProjectIdFromRoute(route)))

const versionOptions = computed(() => datasetVersionsMap.value[selectedDatasetId.value || 0] || [])
const selectedVersion = computed(() => versionOptions.value.find((item) => item.id === selectedVersionId.value) || null)
const splitOptions = computed(() => {
  const options = []
  if ((selectedVersion.value?.test_images || 0) > 0) options.push({ label: 'test', value: 'test' })
  if ((selectedVersion.value?.val_images || 0) > 0) options.push({ label: 'val', value: 'val' })
  if (!options.length) options.push({ label: 'val', value: 'val' })
  return options
})

const scoredModels = computed(() =>
  [...models.value].sort((a, b) => {
    const scoreA = Number(a.latest_score_summary?.total_score ?? -1)
    const scoreB = Number(b.latest_score_summary?.total_score ?? -1)
    if (scoreA !== scoreB) return scoreB - scoreA
    return Number(b.id || 0) - Number(a.id || 0)
  }),
)
const selectedRows = computed(() =>
  comparisonCandidateRows.value.filter((row) => selectedKeys.value.includes(String(row.selection_key))),
)
const basicParameterRows = computed(() =>
  (comparisonData.value?.parameter_rows || []).filter((row: any) => row.category === 'basic'),
)
const advancedParameterRows = computed(() =>
  (comparisonData.value?.parameter_rows || []).filter((row: any) => row.category !== 'basic'),
)
const selectedSingleTrial = computed(() =>
  compareMode.value === 'task_trials' && selectedRows.value.length === 1 ? selectedRows.value[0] : null,
)
const firstFailedResult = computed(() =>
  testResults.value.find((item) => item.status === 'failed' && String(item.error_message || '').trim()),
)
const taskFailedModels = computed(() => {
  const failedModels = selectedTestTask.value?.summary_json?.failed_models
  if (Array.isArray(failedModels) && failedModels.length) {
    return failedModels
  }
  return testResults.value
    .filter((item) => item.status === 'failed' && String(item.error_message || '').trim())
    .map((item) => ({
      model_registration_id: item.model_registration_id,
      model_name: item.model_name,
      model_version: item.model_version,
      error_message: item.error_message,
    }))
})
const selectedTaskHasPartialFailures = computed(() =>
  selectedTestTask.value?.status === 'completed' && Number(selectedTestTask.value?.summary_json?.failed_count || 0) > 0,
)
const selectedTaskPrimaryError = computed(() => {
  const summaryPrimary = String(selectedTestTask.value?.summary_json?.primary_error_message || '').trim()
  if (summaryPrimary) return summaryPrimary

  const taskError = String(selectedTestTask.value?.error_message || '').trim()
  if (taskError && taskError !== '所有模型测试均失败') return taskError

  const resultError = String(firstFailedResult.value?.error_message || '').trim()
  if (resultError) return resultError

  const dispatchError = String(selectedTestTask.value?.summary_json?.last_dispatch_error || '').trim()
  if (dispatchError && dispatchError !== '所有模型测试均失败') return dispatchError

  return taskError
})
const singleTrialHintText = computed(() => {
  if (compareMode.value !== 'task_trials' || !comparisonData.value) return ''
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
const canCreateTestTask = computed(() =>
  Boolean(projectId.value && selectedVersionId.value && testTaskName.value.trim() && selectedModelIds.value.length),
)
const canRunSingleImage = computed(() =>
  Boolean(projectId.value && singleImageModelIds.value.length && singleImageFile.value),
)
const hasRegisteredModels = computed(() => models.value.length > 0)
const showRegistrationGate = computed(() =>
  Boolean(projectId.value) && !hasRegisteredModels.value,
)
const hasActiveTasks = computed(() =>
  testTasks.value.some((item) => ['pending', 'queued', 'running'].includes(item.status)),
)
const hasActiveScores = computed(() =>
  models.value.some((item) => ['pending', 'queued', 'running'].includes(item.latest_score_summary?.status)),
)
const activeScoreCount = computed(() =>
  models.value.filter((item) => ['pending', 'queued', 'running'].includes(item.latest_score_summary?.status)).length,
)
const hasRealtimeJobs = computed(() => hasActiveTasks.value || hasActiveScores.value)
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
  return status === 'failed' || status === 'disabled' ? 'warning' : 'info'
})
const analysisComparisonRows = computed(() => {
  const currentConfig = selectedSingleTrial.value?.config || {}
  const nextConfig = analysisData.value?.next_config || {}
  return Object.entries(nextConfig).map(([parameter, nextValue]) => {
    const currentValue = currentConfig[parameter]
    const change = resolveParameterChange(currentValue, nextValue)
    return {
      parameter,
      current_display: formatParameterValue(currentValue),
      next_display: formatParameterValue(nextValue),
      change_label: change.label,
      change_type: change.type,
    }
  })
})

const parseNumber = (value: unknown) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

const statusTagType = (status: string) => ({
  pending: 'info',
  queued: 'warning',
  running: 'warning',
  completed: 'success',
  failed: 'danger',
}[status] || 'info')

const scoreStatusLabel = (status?: string) => ({
  pending: '排队中',
  queued: '等待调度',
  running: '评分中',
  completed: '已完成',
  failed: '失败',
}[status || ''] || '未评分')

const taskDispatchState = (task: any) => String(task?.summary_json?.dispatch_state || '')

const taskStatusText = (task: any) => {
  const status = String(task?.status || '')
  const dispatchState = taskDispatchState(task)
  if (status === 'pending') return dispatchState === 'dispatch_failed' ? '待重派发' : '等待调度'
  if (status === 'queued') {
    if (dispatchState === 'waiting_gpu') return '等待GPU'
    return '已入队'
  }
  if (status === 'completed' && Number(task?.summary_json?.failed_count || 0) > 0) {
    return '已完成，部分失败'
  }
  return ({
    running: '运行中',
    completed: '已完成',
    failed: '失败',
  } as Record<string, string>)[status] || status || '-'
}

const taskStatusTagType = (task: any) => {
  const status = String(task?.status || '')
  const dispatchState = taskDispatchState(task)
  if (status === 'pending' && dispatchState === 'dispatch_failed') return 'danger'
  if (status === 'pending') return 'info'
  if (status === 'queued') return 'warning'
  if (status === 'completed' && Number(task?.summary_json?.failed_count || 0) > 0) return 'warning'
  return statusTagType(status)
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

const formatScore = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '-'
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric.toFixed(2) : String(value)
}

const formatParameter = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '默认'
  if (Array.isArray(value)) return value.length ? value.join(', ') : '默认'
  if (typeof value === 'number') return formatMetric(value)
  if (typeof value === 'boolean') return value ? 'true' : 'false'
  return String(value)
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
  if (currentValue === undefined) return { label: '新增', type: 'success' as const }
  if (typeof currentValue === 'number' && typeof nextValue === 'number') {
    if (nextValue > currentValue) return { label: '提升', type: 'warning' as const }
    if (nextValue < currentValue) return { label: '降低', type: 'danger' as const }
    return { label: '保持', type: 'info' as const }
  }
  if (currentValue === nextValue) return { label: '保持', type: 'info' as const }
  return { label: '修改', type: 'primary' as const }
}

const metricValue = (metrics: Record<string, any>, keys: string[]) => {
  for (const key of keys) {
    if (metrics?.[key] !== undefined && metrics?.[key] !== null && metrics?.[key] !== '') {
      return metrics[key]
    }
  }
  return null
}

const formatCoords = (coords: number[]) => Array.isArray(coords) ? coords.map((item) => Number(item).toFixed(1)).join(', ') : '-'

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

const summarizeError = (value: unknown) => {
  const text = String(value || '').trim()
  if (!text) return '-'
  const firstLine = text.split('\n').find((line) => line.trim()) || text
  return firstLine.length > 140 ? `${firstLine.slice(0, 140)}...` : firstLine
}

const formatFailedModelLabel = (item: any) => {
  const name = String(item?.model_name || '').trim()
  const version = String(item?.model_version || '').trim()
  if (name && version) return `${name} / ${version}`
  if (name) return name
  return `模型 #${item?.model_registration_id ?? '-'}`
}

const comparisonLabel = (item: any) => {
  if (compareMode.value === 'task_trials') {
    return [item.plan_name, item.exp_no].filter(Boolean).join(' / ')
  }
  return item.task_name || item.title || '-'
}

const ensureAvailableTab = () => {
  if (!hasRegisteredModels.value && activeTab.value !== 'comparison') {
    activeTab.value = 'comparison'
  }
}

const strategyLabel = (strategy: string) => ({
  single: '单次训练',
  grid_search: '网格搜索',
  random_search: '随机搜索',
  bayes_search: '贝叶斯优化',
  glm_bayes_search: 'GLM+Bayes',
}[strategy] || strategy)

const syncRoute = () => {
  const query: Record<string, string> = {}
  if (projectId.value) query.project_id = String(projectId.value)
  if (currentTaskId.value) query.task_id = String(currentTaskId.value)
  query.tab = activeTab.value
  if (activeTab.value === 'testing' && testingTab.value !== 'batch') {
    query.testing_tab = testingTab.value
  }
  if (activeTab.value === 'comparison') {
    query.mode = compareMode.value
    if (compareMode.value === 'project_tasks') {
      query.selection_mode = selectionMode.value
    }
  }
  if (isProjectWorkspaceRoute(route) && projectId.value) {
    router.replace(buildProjectWorkspaceLocation(projectId.value, 'evaluations', query))
    return
  }
  router.replace({ path: '/model-testing', query })
}

const buildDefaultTestTaskName = () => {
  const projectName = projects.value.find((item) => item.id === projectId.value)?.name || 'project'
  const stamp = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '')
  testTaskName.value = `${projectName}-${evaluationSplit.value}-benchmark-${stamp}`
}

const loadProjectModels = async (options: { silent?: boolean } = {}) => {
  if (!projectId.value) {
    models.value = []
    return
  }
  const response = await api.models.getRegistrations({ project_id: projectId.value, page_size: 100 })
  models.value = response.data.items || []
}

const loadProjects = async () => {
  projectsLoading.value = true
  try {
    const response = await api.project.getList({ page_size: 100 })
    projects.value = response.data.items || []
  } finally {
    projectsLoading.value = false
  }
}

const loadTrainingTasks = async (nextProjectId?: number) => {
  trainingTasks.value = []
  if (!nextProjectId) return
  const response = await api.training_tasks.getList({ project_id: nextProjectId, page_size: 200 }).catch(() => ({ data: { items: [] } }))
  trainingTasks.value = response.data.items || []
}

const loadProjectContext = async (options: { silent?: boolean } = {}) => {
  if (!projectId.value) {
    datasets.value = []
    models.value = []
    testTasks.value = []
    testResults.value = []
    selectedTestTask.value = null
    datasetVersionsMap.value = {}
    return
  }

  if (!options.silent) contextLoading.value = true
  try {
    const [datasetResponse] = await Promise.all([
      api.dataset.getList({ project_id: projectId.value, page_size: 100 }),
    ])
    datasets.value = datasetResponse.data.items || []
    await loadProjectModels({ silent: true })

    const versionResponses = await Promise.all(
      datasets.value.map((dataset) => api.dataset.getVersions(String(dataset.id)).catch(() => ({ data: [] }))),
    )
    const nextMap: Record<number, any[]> = {}
    datasets.value.forEach((dataset, index) => {
      nextMap[dataset.id] = versionResponses[index].data || []
    })
    datasetVersionsMap.value = nextMap

    selectedDatasetId.value = datasets.value.find((item) => item.id === selectedDatasetId.value)?.id || datasets.value[0]?.id
    if (selectedDatasetId.value) {
      const versions = datasetVersionsMap.value[selectedDatasetId.value] || []
      selectedVersionId.value = versions.find((item) => item.id === selectedVersionId.value)?.id || versions[0]?.id
    } else {
      selectedVersionId.value = undefined
    }
    evaluationSplit.value = splitOptions.value.find((item) => item.value === 'test') ? 'test' : 'val'
    if (!testTaskName.value) buildDefaultTestTaskName()
  } finally {
    if (!options.silent) contextLoading.value = false
  }
}

const loadTestTasks = async (options: { silent?: boolean } = {}) => {
  if (!projectId.value) {
    testTasks.value = []
    return
  }
  if (!options.silent) testTasksLoading.value = true
  try {
    const response = await api.modelTesting.getTasks({ project_id: projectId.value, page_size: 100 })
    testTasks.value = response.data.items || []
    if (selectedTestTask.value) {
      selectedTestTask.value = testTasks.value.find((item) => item.id === selectedTestTask.value.id) || null
    }
    if (!selectedTestTask.value && testTasks.value.length) {
      selectedTestTask.value = testTasks.value[0]
    }
    if (selectedTestTask.value) {
      await loadTestResults(selectedTestTask.value.id, { silent: options.silent })
    } else {
      testResults.value = []
    }
  } finally {
    if (!options.silent) testTasksLoading.value = false
  }
}

const loadTestResults = async (taskId: number, options: { silent?: boolean } = {}) => {
  if (!options.silent) testResultsLoading.value = true
  try {
    const response = await api.modelTesting.getResults(taskId)
    testResults.value = response.data || []
  } finally {
    if (!options.silent) testResultsLoading.value = false
  }
}

const loadComparisonCandidates = async () => {
  comparisonCandidateRows.value = []
  comparisonData.value = null
  selectedKeys.value = []
  analysisData.value = null
  if (!projectId.value) return
  comparisonCandidatesLoading.value = true
  try {
    if (compareMode.value === 'task_trials') {
      if (!currentTaskId.value) return
      const response = await api.experimentComparison.getTaskTrials({ task_id: currentTaskId.value, status: 'completed' })
      comparisonCandidateRows.value = response.data || []
      return
    }
    const response = await api.experimentComparison.getProjectTasks({
      project_id: projectId.value,
      selection_mode: selectionMode.value,
    })
    comparisonCandidateRows.value = response.data || []
  } finally {
    comparisonCandidatesLoading.value = false
  }
}

const applyRouteState = async () => {
  activeTab.value = (route.query.tab as TopTab) || 'testing'
  testingTab.value = route.query.testing_tab === 'single' ? 'single' : 'batch'
  compareMode.value = route.query.mode === 'project_tasks' ? 'project_tasks' : 'task_trials'
  selectionMode.value = route.query.selection_mode === 'latest_completed' ? 'latest_completed' : 'best_trial'
  projectId.value = resolveProjectIdFromRoute(route) ?? projects.value[0]?.id
  await loadTrainingTasks(projectId.value)
  currentTaskId.value = resolveTaskIdFromRoute(route) ?? trainingTasks.value[0]?.id
  await loadProjectContext()
  ensureAvailableTab()
  await loadTestTasks()
  await loadComparisonCandidates()
}

const restartPolling = () => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
    pollTimer = null
  }
  if (!hasRealtimeJobs.value) return
  pollTimer = window.setInterval(async () => {
    if (pollingInFlight) return
    pollingInFlight = true
    try {
      await Promise.all([
        loadTestTasks({ silent: true }),
        hasActiveScores.value ? loadProjectModels({ silent: true }) : Promise.resolve(),
      ])
    } finally {
      pollingInFlight = false
    }
  }, 5000)
}

const handleProjectChange = async () => {
  currentTaskId.value = undefined
  selectedTestTask.value = null
  selectedDatasetId.value = undefined
  selectedVersionId.value = undefined
  selectedModelIds.value = []
  singleImageModelIds.value = []
  testTaskName.value = ''
  comparisonData.value = null
  selectedKeys.value = []
  analysisData.value = null
  await loadTrainingTasks(projectId.value)
  currentTaskId.value = trainingTasks.value[0]?.id
  syncRoute()
  await loadProjectContext()
  await loadTestTasks()
  await loadComparisonCandidates()
}

const handleTaskChange = async () => {
  comparisonData.value = null
  selectedKeys.value = []
  analysisData.value = null
  syncRoute()
  await loadComparisonCandidates()
}

const handleTopTabChange = () => {
  if ((activeTab.value === 'testing' || activeTab.value === 'scoring') && !hasRegisteredModels.value) {
    activeTab.value = 'comparison'
    ElMessage.warning('请先在模型中心注册模型，再进行模型测试或评分')
  }
  syncRoute()
}

const handleTestingTabChange = () => {
  syncRoute()
}

const handleCompareModeChange = async () => {
  comparisonData.value = null
  selectedKeys.value = []
  analysisData.value = null
  syncRoute()
  await loadComparisonCandidates()
}

const handleSelectionModeChange = async () => {
  syncRoute()
  await loadComparisonCandidates()
}

const handleDatasetChange = () => {
  const versions = datasetVersionsMap.value[selectedDatasetId.value || 0] || []
  selectedVersionId.value = versions[0]?.id
}

const handleVersionChange = () => {
  evaluationSplit.value = splitOptions.value.find((item) => item.value === 'test') ? 'test' : 'val'
}

const selectTestTask = async (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  selectedTestTask.value = row
  await loadTestResults(row.id)
}

const createBatchTask = async () => {
  if (!canCreateTestTask.value || !projectId.value || !selectedVersionId.value) return
  creatingTestTask.value = true
  try {
    const response = await api.modelTesting.createTask({
      project_id: projectId.value,
      dataset_version_id: selectedVersionId.value,
      evaluation_split: evaluationSplit.value,
      name: testTaskName.value.trim(),
      model_registration_ids: selectedModelIds.value,
    })
    selectedTestTask.value = response.data
    ElMessage.success('模型评测任务已创建，GPU 空闲后会自动启动')
    await loadTestTasks()
    buildDefaultTestTaskName()
  } finally {
    creatingTestTask.value = false
  }
}

const handleSingleImageChange = (file: UploadFile) => {
  singleImageFile.value = file.raw || null
}

const handleSingleImageRemove = () => {
  singleImageFile.value = null
}

const runSingleImageInference = async () => {
  if (!canRunSingleImage.value || !projectId.value || !singleImageFile.value) return
  singleImageRunning.value = true
  singleImageResults.value = []
  try {
    const formData = new FormData()
    formData.append('project_id', String(projectId.value))
    formData.append('model_registration_ids', JSON.stringify(singleImageModelIds.value))
    formData.append('confidence', String(singleImageForm.value.confidence))
    formData.append('iou', String(singleImageForm.value.iou))
    formData.append('imgsz', String(singleImageForm.value.imgsz))
    formData.append('file', singleImageFile.value)
    const response = await api.modelTesting.singleImage(formData)
    singleImageResults.value = response.data.results || []
    ElMessage.success('单图试用完成')
  } finally {
    singleImageRunning.value = false
  }
}

const runScore = async (row: any) => {
  scoreSubmittingId.value = row.id
  try {
    const response = await api.models.createScore(row.id)
    ElMessage.success(response.data?.status === 'completed' ? '模型评分已完成' : '评分任务已提交，系统会自动调度')
    await loadProjectContext()
  } finally {
    scoreSubmittingId.value = null
  }
}

const openScoreDetail = async (row: any) => {
  scoreDetailVisible.value = true
  scoreDetailLoading.value = true
  scoreDetailData.value = null
  try {
    const response = await api.models.getLatestScore(row.id)
    scoreDetailData.value = response.data
  } finally {
    scoreDetailLoading.value = false
  }
}

const openTaskErrorDetail = () => {
  if (!selectedTaskPrimaryError.value) return
  testErrorDetailTitle.value = selectedTaskHasPartialFailures.value ? '任务失败详情（部分模型失败）' : '任务失败详情'
  testErrorDetailContent.value = selectedTaskPrimaryError.value
  testErrorDetailVisible.value = true
}

const openResultErrorDetail = (row: any) => {
  const modelLabel = [row?.model_name, row?.model_version].filter(Boolean).join(' / ') || `模型 #${row?.model_registration_id || '-'}`
  testErrorDetailTitle.value = `${modelLabel} 错误详情`
  testErrorDetailContent.value = String(row?.error_message || '')
  testErrorDetailVisible.value = true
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
  const key = String(row.selection_key)
  if (selectedKeys.value.includes(key)) return false
  if (compareMode.value === 'project_tasks' && !row.trial_id) return true
  return selectedKeys.value.length >= 5
}

const clearComparisonSelection = () => {
  selectedKeys.value = []
  comparisonData.value = null
  analysisData.value = null
}

const runComparison = async () => {
  if (selectedKeys.value.length === 0) return
  const rows = comparisonCandidateRows.value.filter((row) => selectedKeys.value.includes(String(row.selection_key)))
  comparisonLoading.value = true
  try {
    if (compareMode.value === 'task_trials') {
      const response = await api.experimentComparison.compareTaskTrials({
        trial_ids: rows.map((row) => Number(row.trial_id)),
      })
      comparisonData.value = response.data
    } else {
      const response = await api.experimentComparison.compareProjectTasks({
        task_ids: rows.map((row) => Number(row.task_id)),
        selection_mode: selectionMode.value,
      })
      comparisonData.value = response.data
    }
  } finally {
    comparisonLoading.value = false
  }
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
    await router.push(buildProjectWorkspaceLocation(
      response.data?.project_id || selectedSingleTrial.value.project_id,
      'training',
      response.data?.task_id ? { task_id: response.data.task_id } : undefined,
    ))
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.detail || '启动混合优化失败')
  } finally {
    hybridSubmitting.value = false
  }
}

const openTraining = () => {
  if (!projectId.value) return
  router.push(buildProjectTrainingCenterLocation(projectId.value, currentTaskId.value ? { task_id: currentTaskId.value } : undefined))
}

const openTrainingReport = () => {
  if (!projectId.value || !currentTaskId.value) return
  router.push(buildProjectWorkspaceLocation(projectId.value, 'reports', { task_id: currentTaskId.value }))
}

const openModelsCenter = () => {
  if (!projectId.value) return
  router.push(buildProjectWorkspaceLocation(projectId.value, 'models', {
    tab: hasRegisteredModels.value ? 'library' : 'registration',
    ...(currentTaskId.value ? { task_id: currentTaskId.value } : {}),
  }))
}

const switchToComparison = () => {
  activeTab.value = 'comparison'
  syncRoute()
}

watch(splitOptions, (options) => {
  if (!options.find((item) => item.value === evaluationSplit.value)) {
    evaluationSplit.value = (options[0]?.value || 'val') as 'test' | 'val'
  }
})

watch(hasRealtimeJobs, () => {
  restartPolling()
}, { immediate: true })

watch(hasRegisteredModels, () => {
  ensureAvailableTab()
})

watch(
  () => route.fullPath,
  async () => {
    if (!initialized.value) return
    const isTestingRoute = route.path === '/model-testing' || route.meta.workspaceSection === 'evaluations'
    if (!isTestingRoute) return
    await applyRouteState()
  },
)

watch(
  () => [compareMode.value, selectedSingleTrial.value?.trial_id, comparisonData.value?.total_selected] as const,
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
)

watch(hybridPreviewDialogVisible, (visible) => {
  if (!visible) {
    hybridPreviewLoading.value = false
    hybridSubmitting.value = false
    hybridPreviewData.value = null
  }
})

watch(testErrorDetailVisible, (visible) => {
  if (!visible) {
    testErrorDetailTitle.value = '错误详情'
    testErrorDetailContent.value = ''
  }
})

onMounted(async () => {
  await loadProjects()
  await applyRouteState()
  initialized.value = true
})

onBeforeUnmount(() => {
  if (pollTimer !== null) {
    window.clearInterval(pollTimer)
  }
})
</script>

<style scoped>
.mt-16 {
  margin-top: 16px;
}

.mt-12 {
  margin-top: 12px;
}

.mb-16 {
  margin-bottom: 16px;
}

.page-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.context-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(220px, 1.2fr)) repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.context-grid__item {
  margin-bottom: 0;
}

.context-card,
.summary-card,
.selected-card,
.inference-card,
.analysis-card {
  background: #111827;
  border: 1px solid #243140;
  border-radius: 16px;
  color: #e5eef9;
}

.context-card {
  padding: 16px 18px;
}

.context-card__label,
.summary-card__label {
  display: block;
  font-size: 12px;
  color: #9fb2c8;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.context-card__value,
.summary-card__value {
  display: block;
  margin-top: 8px;
  line-height: 1.5;
  color: #f8fafc;
}

.context-hints,
.result-summary,
.next-config-grid,
.analysis-meta {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.context-hints {
  margin-top: 16px;
}

.editor-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.editor-grid__item {
  margin-bottom: 0;
}

.editor-grid__item--wide {
  grid-column: span 2;
}

.editor-grid__item--full {
  grid-column: 1 / -1;
}

.action-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

.empty-state {
  min-height: 220px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8ba0b8;
  text-align: center;
}

.inference-grid,
.selected-grid,
.summary-grid,
.analysis-recommendations {
  display: grid;
  gap: 16px;
}

.inference-grid {
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
}

.selected-grid {
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
}

.summary-grid {
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
}

.analysis-recommendations {
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

.summary-card,
.selected-card,
.analysis-card {
  padding: 16px;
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

.gate-panel {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: center;
}

.gate-panel__title {
  display: block;
  margin-bottom: 8px;
  color: #f8fafc;
}

.gate-panel__text {
  margin: 0;
  color: #8ba0b8;
  line-height: 1.7;
}

.gate-panel__actions {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.toolbar-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.toolbar-item {
  margin-bottom: 0;
}

.metric-best {
  color: #14f1d9;
  font-weight: 700;
}

.analysis-section {
  margin-top: 16px;
}

.analysis-section h4,
.section-title {
  margin: 0 0 12px;
}

.analysis-body,
.detail-wrap {
  min-height: 140px;
}

.analysis-card p {
  margin: 8px 0 0;
  line-height: 1.6;
}

.analysis-list {
  margin: 0;
  padding-left: 18px;
}

.analysis-compare__current {
  color: #9fb2c8;
}

.analysis-compare__next {
  color: #14f1d9;
}

.task-error-panel {
  padding: 16px 18px;
  background: rgba(127, 29, 29, 0.18);
  border: 1px solid rgba(248, 113, 113, 0.32);
  border-radius: 14px;
}

.task-error-panel__header {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.task-error-panel__content {
  min-width: 0;
}

.task-error-panel__title {
  display: block;
  color: #fecaca;
}

.task-error-panel__message {
  margin: 8px 0 0;
  color: #fee2e2;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.task-error-panel__actions {
  flex-shrink: 0;
}

.task-error-panel__tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.error-cell {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.error-cell__text {
  min-width: 0;
  flex: 1;
  line-height: 1.5;
  word-break: break-word;
}

.error-detail {
  max-height: 70vh;
  overflow: auto;
  background: #07111b;
  border: 1px solid #243140;
  border-radius: 12px;
}

.error-detail__content {
  margin: 0;
  padding: 16px 18px;
  color: #e5eef9;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
  font-size: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.inference-card {
  overflow: hidden;
}

.inference-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 16px 18px;
  border-bottom: 1px solid rgba(54, 82, 108, 0.7);
}

.inference-card__sub {
  margin-top: 4px;
  font-size: 12px;
  color: #8ba0b8;
}

.inference-card__image {
  display: block;
  width: 100%;
  max-height: 360px;
  object-fit: contain;
  background: #081018;
}

.inference-card__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 260px;
  color: #8ba0b8;
  background: rgba(8, 16, 24, 0.9);
}

.inference-card__meta {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 12px 18px;
  font-size: 12px;
  color: #8ba0b8;
}

@media (max-width: 1280px) {
  .context-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .editor-grid,
  .toolbar-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .context-grid,
  .editor-grid,
  .toolbar-grid,
  .inference-grid {
    grid-template-columns: 1fr;
  }

  .task-error-panel__header,
  .error-cell {
    flex-direction: column;
  }

  .editor-grid__item--wide,
  .editor-grid__item--full {
    grid-column: auto;
  }

  .page-actions,
  .candidate-toolbar,
  .candidate-toolbar__actions,
  .gate-panel,
  .gate-panel__actions {
    flex-direction: column;
    align-items: stretch;
  }

  .action-row {
    justify-content: stretch;
  }
}
</style>
