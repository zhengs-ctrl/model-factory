<template>
  <div class="models-center-view">
    <PageHeader
      title="模型中心"
      subtitle="统一管理模型注册、综合测试验收和上线审核"
      description="模型中心承接训练产物进入正式流转后的全部动作。推荐链路是：注册模型 -> 模型测试与评分 -> 综合测试验收 -> 提交上线审核。"
    >
      <template #actions>
        <div class="page-actions">
          <el-button :disabled="!selectedProjectId" @click="openTraining">返回训练管理</el-button>
          <el-button :disabled="!selectedProjectId" @click="openEvaluation">模型测试</el-button>
          <el-button type="primary" :disabled="!selectedProjectId" @click="openProjectDetail">项目详情</el-button>
        </div>
      </template>
    </PageHeader>

    <WorkflowContextPanel
      eyebrow="Model Hub"
      title="模型资产在这里完成注册、流转与审批"
      description="推荐使用路径：训练完成后先在“待注册产物”登记为模型，再进入模型测试页完成批量评测、单图试用或评分，然后回到这里做综合测试验收和上线审核。"
      :items="contextItems"
    >
      <template #actions>
        <el-tag effect="plain">结构: 项目 > 任务 > 模型中心</el-tag>
        <el-tag effect="plain" type="success">模型详情已并入模型库</el-tag>
        <el-tag effect="plain" type="warning">综合测试是上线前门禁</el-tag>
      </template>
    </WorkflowContextPanel>

    <SectionPanel title="当前上下文" :loading="projectsLoading || contextLoading">
      <div class="context-grid">
        <el-form-item label="项目" class="context-grid__item">
          <el-select
            v-model="selectedProjectId"
            clearable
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
            v-model="selectedTaskId"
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
          <span class="context-card__label">待注册产物</span>
          <strong class="context-card__value">{{ pendingArtifacts.length }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">模型库</span>
          <strong class="context-card__value">{{ filteredModels.length }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">待审批申请</span>
          <strong class="context-card__value">{{ pendingReleaseCount }}</strong>
        </div>
        <div class="context-card">
          <span class="context-card__label">已完成验收</span>
          <strong class="context-card__value">{{ acceptedModelCount }}</strong>
        </div>
      </div>
    </SectionPanel>

    <el-tabs v-model="activeTab" class="mt-16" @tab-change="handleTopTabChange">
      <el-tab-pane label="待注册产物" name="registration">
        <SectionPanel title="训练产物" :loading="contextLoading">
          <div class="toolbar-row">
            <div class="hint-text">只展示当前范围内尚未注册的 `.pt` 权重产物。注册完成后会自动进入模型库。</div>
            <el-tag effect="plain">当前可注册 {{ pendingArtifacts.length }} 个</el-tag>
          </div>

          <el-table :data="pendingArtifacts" empty-text="当前范围内暂无待注册产物">
            <el-table-column prop="name" label="产物" min-width="180" show-overflow-tooltip />
            <el-table-column label="项目" min-width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ projectNameById(row.project_id) }}</template>
            </el-table-column>
            <el-table-column label="任务" min-width="170" show-overflow-tooltip>
              <template #default="{ row }">{{ taskNameByArtifact(row) }}</template>
            </el-table-column>
            <el-table-column label="Trial" width="110">
              <template #default="{ row }">{{ trialLabel(row.trial_id) }}</template>
            </el-table-column>
            <el-table-column label="mAP50" width="100">
              <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
            </el-table-column>
            <el-table-column label="大小" width="120">
              <template #default="{ row }">{{ formatBytes(row.file_size) }}</template>
            </el-table-column>
            <el-table-column label="创建时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="220" fixed="right">
              <template #default="{ row }">
                <el-button text @click="openTraining(row.project_id, taskIdByTrial(row.trial_id))">查看来源训练</el-button>
                <el-button text type="primary" @click="openRegisterDialog(row)">注册模型</el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-tab-pane>

      <el-tab-pane label="模型库" name="library">
        <SectionPanel title="已注册模型" :loading="contextLoading">
          <div class="toolbar-row toolbar-row--stack">
            <div class="toolbar-group">
              <span class="toolbar-label">状态筛选</span>
              <el-segmented v-model="libraryStatusFilter" :options="libraryStatusOptions" />
            </div>
            <div class="toolbar-group">
              <el-tag effect="plain">点击“查看详情”后，在右侧抽屉中完成评分、状态流转和提交审批。</el-tag>
            </div>
          </div>

          <el-table :data="filteredModels" empty-text="当前范围内暂无已注册模型" @row-click="openModelDrawer">
            <el-table-column prop="name" label="模型" min-width="180" show-overflow-tooltip />
            <el-table-column prop="version" label="版本" width="120" />
            <el-table-column label="项目" min-width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ projectNameById(row.project_id) }}</template>
            </el-table-column>
            <el-table-column label="任务" min-width="170" show-overflow-tooltip>
              <template #default="{ row }">{{ taskNameByRegistration(row) }}</template>
            </el-table-column>
            <el-table-column label="Trial" width="110">
              <template #default="{ row }">{{ trialLabel(row.trial_id) }}</template>
            </el-table-column>
            <el-table-column label="状态" width="110">
              <template #default="{ row }">
                <el-tag :type="modelStatusTagType(row.status)" effect="plain">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="评分" width="110">
              <template #default="{ row }">{{ scoreStatusLabel(row.latest_score_summary?.status) }}</template>
            </el-table-column>
            <el-table-column label="综合分" width="100">
              <template #default="{ row }">{{ formatScore(row.latest_score_summary?.total_score) }}</template>
            </el-table-column>
            <el-table-column label="mAP50" width="100">
              <template #default="{ row }">{{ formatMetric(row.map50) }}</template>
            </el-table-column>
            <el-table-column label="更新时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="320" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" @click.stop="openModelDrawer(row)">查看详情</el-button>
                <el-button text :loading="scoreSubmittingId === row.id" @click.stop="createScore(row)">
                  {{ row.latest_score_summary ? '重新评分' : '发起评分' }}
                </el-button>
                <el-button text @click.stop="openValidationTab(row)">综合验收</el-button>
                <el-button text :disabled="!canSubmitForApproval(row)" @click.stop="openReleaseDialog(row)">提交审核</el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-tab-pane>

      <el-tab-pane label="综合测试验收" name="validation">
        <SectionPanel title="发布前综合测试" :loading="contextLoading">
          <div class="toolbar-row toolbar-row--stack">
            <div class="toolbar-group">
              <span class="toolbar-label">数据集</span>
              <el-select
                v-model="selectedValidationDatasetId"
                clearable
                filterable
                placeholder="选择数据集"
                style="width: 220px"
                @change="handleValidationDatasetChange"
              >
                <el-option v-for="dataset in datasets" :key="dataset.id" :label="dataset.name" :value="dataset.id" />
              </el-select>
              <el-select
                v-model="selectedValidationVersionId"
                filterable
                placeholder="选择版本"
                style="width: 300px"
                @change="handleValidationVersionChange"
              >
                <el-option
                  v-for="version in validationVersionOptions"
                  :key="version.id"
                  :label="`${version.version} · train ${version.train_images} / val ${version.val_images} / test ${version.test_images}`"
                  :value="version.id"
                />
              </el-select>
              <el-segmented v-model="validationSplit" :options="validationSplitOptions" />
            </div>
            <div class="toolbar-group">
              <el-tag effect="plain">通过综合测试后，模型才允许提交上线审核。</el-tag>
              <el-tag v-if="selectedValidationVersion" effect="plain" type="info">
                当前验收版本: {{ validationVersionLabel(selectedValidationVersion.id) }}
              </el-tag>
            </div>
          </div>

          <el-table :data="validationCandidateModels" empty-text="当前范围内暂无可验收模型">
            <el-table-column prop="name" label="模型" min-width="180" show-overflow-tooltip />
            <el-table-column prop="version" label="版本" width="120" />
            <el-table-column label="任务" min-width="170" show-overflow-tooltip>
              <template #default="{ row }">{{ taskNameByRegistration(row) }}</template>
            </el-table-column>
            <el-table-column label="技术状态" width="110">
              <template #default="{ row }">
                <el-tag :type="modelStatusTagType(row.status)" effect="plain">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="最近验收" width="130">
              <template #default="{ row }">{{ validationStatusLabel(latestAcceptanceTaskForModel(row.id)?.status) }}</template>
            </el-table-column>
            <el-table-column label="最近验收版本" min-width="180" show-overflow-tooltip>
              <template #default="{ row }">
                {{ validationVersionLabel(latestAcceptanceTaskForModel(row.id)?.dataset_version_id) }}
              </template>
            </el-table-column>
            <el-table-column label="mAP50" width="100">
              <template #default="{ row }">{{ formatMetric(latestAcceptanceMetric(row.id, ['map50', 'metrics/mAP50(B)'])) }}</template>
            </el-table-column>
            <el-table-column label="Precision" width="100">
              <template #default="{ row }">{{ formatMetric(latestAcceptanceMetric(row.id, ['precision', 'metrics/precision(B)'])) }}</template>
            </el-table-column>
            <el-table-column label="验收时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(latestAcceptanceTaskForModel(row.id)?.finished_at || latestAcceptanceTaskForModel(row.id)?.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="280" fixed="right">
              <template #default="{ row }">
                <el-button
                  text
                  type="primary"
                  :loading="validationSubmittingId === row.id"
                  :disabled="!canRunValidation(row)"
                  @click.stop="startValidation(row)"
                >
                  发起验收
                </el-button>
                <el-button text @click.stop="openModelDrawer(row)">查看模型</el-button>
                <el-button
                  text
                  :disabled="!latestAcceptanceTaskForModel(row.id)"
                  @click.stop="selectValidationTask(latestAcceptanceTaskForModel(row.id)?.id)"
                >
                  查看结果
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>

        <el-row :gutter="16" class="mt-16">
          <el-col :xs="24" :xl="10">
            <SectionPanel title="验收历史" :loading="contextLoading">
              <el-table :data="acceptanceTasks" empty-text="当前范围内暂无验收任务" @row-click="selectValidationTask">
                <el-table-column prop="name" label="任务名" min-width="180" show-overflow-tooltip />
                <el-table-column label="目标模型" min-width="170" show-overflow-tooltip>
                  <template #default="{ row }">{{ registrationById(row.summary_json?.target_registration_id)?.name || '-' }}</template>
                </el-table-column>
                <el-table-column label="版本" min-width="160" show-overflow-tooltip>
                  <template #default="{ row }">{{ validationVersionLabel(row.dataset_version_id) }}</template>
                </el-table-column>
                <el-table-column label="状态" width="110">
                  <template #default="{ row }">
                    <el-tag :type="releaseStatusTagType(row.status === 'completed' ? 'approved' : row.status === 'failed' ? 'rejected' : 'pending')" effect="plain">
                      {{ row.status }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="时间" min-width="170">
                  <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
                </el-table-column>
              </el-table>
            </SectionPanel>
          </el-col>

          <el-col :xs="24" :xl="14">
            <SectionPanel :title="selectedAcceptanceTask ? `验收详情 · ${selectedAcceptanceTask.name}` : '验收详情'" :loading="validationResultsLoading">
              <template v-if="selectedAcceptanceTask">
                <div class="toolbar-row">
                  <div class="toolbar-group">
                    <el-tag effect="plain">目标模型: {{ registrationById(selectedAcceptanceTask.summary_json?.target_registration_id)?.name || '-' }}</el-tag>
                    <el-tag effect="plain">验收版本: {{ validationVersionLabel(selectedAcceptanceTask.dataset_version_id) }}</el-tag>
                    <el-tag effect="plain">split: {{ selectedAcceptanceTask.evaluation_split }}</el-tag>
                  </div>
                </div>
                <el-table :data="selectedAcceptanceResults" empty-text="当前验收任务暂无结果">
                  <el-table-column prop="model_name" label="模型" min-width="150" />
                  <el-table-column label="状态" width="100">
                    <template #default="{ row }">
                      <el-tag :type="releaseStatusTagType(row.status === 'completed' ? 'approved' : row.status === 'failed' ? 'rejected' : 'pending')" effect="plain">
                        {{ row.status }}
                      </el-tag>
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
                    <template #default="{ row }">{{ row.error_message || '-' }}</template>
                  </el-table-column>
                </el-table>
              </template>
              <div v-else class="hint-text">从左侧选择一个验收任务后，这里展示最终综合测试结果。</div>
            </SectionPanel>
          </el-col>
        </el-row>
      </el-tab-pane>

      <el-tab-pane label="上线审核" name="approval">
        <SectionPanel title="上线审核申请" :loading="contextLoading">
          <div class="toolbar-row toolbar-row--stack">
            <div class="toolbar-group">
              <span class="toolbar-label">审核状态</span>
              <el-segmented v-model="approvalStatusFilter" :options="approvalStatusOptions" />
            </div>
            <div class="toolbar-group">
              <el-tag effect="plain">只有完成综合测试验收的 verified 模型才应提交上线审核。</el-tag>
            </div>
          </div>

          <el-table :data="filteredReleases" empty-text="当前范围内暂无发布申请">
            <el-table-column prop="id" label="申请单" width="90" />
            <el-table-column label="模型" min-width="180" show-overflow-tooltip>
              <template #default="{ row }">{{ registrationById(row.model_registration_id)?.name || `#${row.model_registration_id}` }}</template>
            </el-table-column>
            <el-table-column label="版本" width="120">
              <template #default="{ row }">{{ registrationById(row.model_registration_id)?.version || row.version }}</template>
            </el-table-column>
            <el-table-column label="项目" min-width="150" show-overflow-tooltip>
              <template #default="{ row }">{{ projectNameById(row.project_id) }}</template>
            </el-table-column>
            <el-table-column label="任务" min-width="170" show-overflow-tooltip>
              <template #default="{ row }">{{ taskNameByRelease(row) }}</template>
            </el-table-column>
            <el-table-column label="综合分" width="100">
              <template #default="{ row }">{{ formatScore(registrationById(row.model_registration_id)?.latest_score_summary?.total_score) }}</template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="releaseStatusTagType(row.status)" effect="plain">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="requester" label="申请人" width="120" />
            <el-table-column prop="notes" label="说明" min-width="220" show-overflow-tooltip />
            <el-table-column label="申请时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="260" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" @click="jumpToModel(row.model_registration_id)">查看模型</el-button>
                <el-button
                  v-if="row.status === 'pending'"
                  text
                  type="success"
                  :loading="releaseActionId === row.id && releaseActionType === 'approve'"
                  @click="approveRelease(row)"
                >
                  通过
                </el-button>
                <el-button
                  v-if="row.status === 'pending'"
                  text
                  type="danger"
                  :loading="releaseActionId === row.id && releaseActionType === 'reject'"
                  @click="rejectRelease(row)"
                >
                  驳回
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="registerDialogVisible" title="注册模型" width="560px" append-to-body>
      <el-form label-position="top">
        <el-form-item label="所属项目">
          <el-input :model-value="projectNameById(registerForm.project_id)" disabled />
        </el-form-item>
        <el-form-item label="模型名称">
          <el-input v-model="registerForm.name" />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="registerForm.version" />
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="registerForm.tags" multiple allow-create filterable default-first-option style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="registerForm.notes" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="registerSubmitting" @click="registerModel">注册</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="releaseDialogVisible" title="提交上线审核" width="560px" append-to-body>
      <el-form label-position="top">
        <el-form-item label="模型">
          <el-input :model-value="releaseForm.model_label" disabled />
        </el-form-item>
        <el-form-item label="版本">
          <el-input v-model="releaseForm.version" />
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="releaseForm.notes" type="textarea" :rows="4" placeholder="补充本次上线审核说明，例如用途、风险和交付备注" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="releaseDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="releaseSubmitting" @click="submitRelease">提交审核</el-button>
      </template>
    </el-dialog>

    <el-drawer
      v-model="modelDrawerVisible"
      size="760px"
      append-to-body
      :title="selectedModel ? `${selectedModel.name} / ${selectedModel.version}` : '模型详情'"
    >
      <div v-if="selectedModel" class="drawer-body">
        <div class="summary-grid">
          <div class="summary-card">
            <span class="summary-card__label">项目</span>
            <strong class="summary-card__value">{{ projectNameById(selectedModel.project_id) }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">任务</span>
            <strong class="summary-card__value">{{ taskNameByRegistration(selectedModel) }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">当前状态</span>
            <strong class="summary-card__value">{{ selectedModel.status }}</strong>
          </div>
          <div class="summary-card">
            <span class="summary-card__label">综合分</span>
            <strong class="summary-card__value">{{ formatScore(selectedModel.latest_score_summary?.total_score) }}</strong>
          </div>
        </div>

        <SectionPanel title="基础信息" class="mt-16">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="模型名称">{{ selectedModel.name }}</el-descriptions-item>
            <el-descriptions-item label="版本">{{ selectedModel.version }}</el-descriptions-item>
            <el-descriptions-item label="Trial">{{ trialLabel(selectedModel.trial_id) }}</el-descriptions-item>
            <el-descriptions-item label="基础模型">{{ selectedModel.base_model || '-' }}</el-descriptions-item>
            <el-descriptions-item label="权重大小">{{ formatBytes(selectedModel.weight_size) }}</el-descriptions-item>
            <el-descriptions-item label="评分状态">{{ scoreStatusLabel(selectedModel.latest_score_summary?.status) }}</el-descriptions-item>
            <el-descriptions-item label="mAP50">{{ formatMetric(selectedModel.map50) }}</el-descriptions-item>
            <el-descriptions-item label="mAP50-95">{{ formatMetric(selectedModel.map50_95) }}</el-descriptions-item>
            <el-descriptions-item label="Precision">{{ formatMetric(selectedModel.precision) }}</el-descriptions-item>
            <el-descriptions-item label="Recall">{{ formatMetric(selectedModel.recall) }}</el-descriptions-item>
            <el-descriptions-item label="标签" :span="2">{{ (selectedModel.tags || []).join(', ') || '-' }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ selectedModel.notes || '-' }}</el-descriptions-item>
          </el-descriptions>
        </SectionPanel>

        <SectionPanel title="综合测试验收状态" class="mt-16">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="最近验收状态">
              {{ validationStatusLabel(latestAcceptanceTaskForModel(selectedModel.id)?.status) }}
            </el-descriptions-item>
            <el-descriptions-item label="验收数据版本">
              {{ validationVersionLabel(latestAcceptanceTaskForModel(selectedModel.id)?.dataset_version_id) }}
            </el-descriptions-item>
            <el-descriptions-item label="最近验收时间">
              {{ formatDateTime(latestAcceptanceTaskForModel(selectedModel.id)?.finished_at || latestAcceptanceTaskForModel(selectedModel.id)?.created_at) }}
            </el-descriptions-item>
            <el-descriptions-item label="最近验收 mAP50">
              {{ formatMetric(latestAcceptanceMetric(selectedModel.id, ['map50', 'metrics/mAP50(B)'])) }}
            </el-descriptions-item>
          </el-descriptions>
        </SectionPanel>

        <SectionPanel title="操作" class="mt-16">
          <el-alert
            v-if="!canSubmitForApproval(selectedModel)"
            title="当前模型需先完成综合测试验收，才可提交上线审核。"
            type="warning"
            :closable="false"
            show-icon
            class="mb-16"
          />
          <div class="drawer-actions">
            <el-button :loading="scoreSubmittingId === selectedModel.id" @click="createScore(selectedModel)">
              {{ selectedModel.latest_score_summary ? '重新评分' : '发起评分' }}
            </el-button>
            <el-button :disabled="selectedModel.status !== 'testing'" @click="updateModelStatus(selectedModel, 'verified')">
              标记为 verified
            </el-button>
            <el-button @click="openValidationTab(selectedModel)">
              去综合验收
            </el-button>
            <el-button :disabled="!canSubmitForApproval(selectedModel)" type="primary" @click="openReleaseDialog(selectedModel)">
              提交审核
            </el-button>
            <el-button
              :disabled="!['verified', 'deployed'].includes(selectedModel.status)"
              type="danger"
              @click="updateModelStatus(selectedModel, 'deprecated')"
            >
              废弃模型
            </el-button>
            <el-button @click="openTraining(selectedModel.project_id, taskIdByTrial(selectedModel.trial_id))">查看来源训练</el-button>
          </div>
        </SectionPanel>

        <SectionPanel title="发布申请记录" class="mt-16">
          <el-table :data="selectedModelReleases" empty-text="当前模型暂无发布申请">
            <el-table-column prop="id" label="申请单" width="90" />
            <el-table-column prop="status" label="状态" width="110">
              <template #default="{ row }">
                <el-tag :type="releaseStatusTagType(row.status)" effect="plain">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="requester" label="申请人" width="120" />
            <el-table-column prop="reviewer" label="审批人" width="120" />
            <el-table-column prop="notes" label="说明" min-width="180" show-overflow-tooltip />
            <el-table-column label="创建时间" min-width="170">
              <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatBytes, formatDateTime } from '@/utils/format'
import { shouldIgnoreContainerClick } from '@/utils/interaction'
import { buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute, resolveTaskIdFromRoute } from '@/utils/projectRoutes'

type ModelsTab = 'registration' | 'library' | 'validation' | 'approval'
type LibraryStatus = 'all' | 'testing' | 'verified' | 'deployed' | 'deprecated'
type ApprovalStatus = 'all' | 'pending' | 'approved' | 'rejected'

const route = useRoute()
const router = useRouter()

const projectsLoading = ref(false)
const contextLoading = ref(false)
const activeTab = ref<ModelsTab>('library')
const libraryStatusFilter = ref<LibraryStatus>('all')
const approvalStatusFilter = ref<ApprovalStatus>('pending')
const initialized = ref(false)
const validationResultsLoading = ref(false)
const validationSubmittingId = ref<number | null>(null)

const projects = ref<any[]>([])
const trainingTasks = ref<any[]>([])
const trials = ref<any[]>([])
const datasets = ref<any[]>([])
const artifacts = ref<any[]>([])
const registeredModels = ref<any[]>([])
const releases = ref<any[]>([])
const modelTestTasks = ref<any[]>([])
const datasetVersionsMap = ref<Record<number, any[]>>({})
const validationResultsByTask = ref<Record<number, any[]>>({})

const selectedProjectId = ref<number | undefined>()
const selectedTaskId = ref<number | undefined>()
const selectedModel = ref<any | null>(null)
const modelDrawerVisible = ref(false)
const selectedValidationDatasetId = ref<number | undefined>()
const selectedValidationVersionId = ref<number | undefined>()
const validationSplit = ref<'test' | 'val'>('test')
const selectedAcceptanceTaskId = ref<number | null>(null)
const projectSelectionLocked = computed(() => isProjectWorkspaceRoute(route) && Boolean(resolveProjectIdFromRoute(route)))

const registerDialogVisible = ref(false)
const registerSubmitting = ref(false)
const activeArtifact = ref<any | null>(null)
const registerForm = reactive({
  project_id: 0,
  name: '',
  version: 'v1.0.0',
  tags: [] as string[],
  notes: '',
})

const releaseDialogVisible = ref(false)
const releaseSubmitting = ref(false)
const releaseModel = ref<any | null>(null)
const releaseForm = reactive({
  version: '',
  notes: '',
  model_label: '',
})

const scoreSubmittingId = ref<number | null>(null)
const releaseActionId = ref<number | null>(null)
const releaseActionType = ref<'approve' | 'reject' | ''>('')

const libraryStatusOptions = [
  { label: '全部', value: 'all' },
  { label: 'testing', value: 'testing' },
  { label: 'verified', value: 'verified' },
  { label: 'deployed', value: 'deployed' },
  { label: 'deprecated', value: 'deprecated' },
]

const approvalStatusOptions = [
  { label: '待审批', value: 'pending' },
  { label: '全部', value: 'all' },
  { label: '已通过', value: 'approved' },
  { label: '已驳回', value: 'rejected' },
]

const validationSplitOptions = computed(() => {
  const options = []
  if ((selectedValidationVersion.value?.test_images || 0) > 0) options.push({ label: 'test', value: 'test' })
  if ((selectedValidationVersion.value?.val_images || 0) > 0) options.push({ label: 'val', value: 'val' })
  if (!options.length) options.push({ label: 'val', value: 'val' })
  return options
})

const projectMap = computed(() =>
  projects.value.reduce((acc: Record<number, any>, item: any) => {
    acc[item.id] = item
    return acc
  }, {}),
)

const taskMap = computed(() =>
  trainingTasks.value.reduce((acc: Record<number, any>, item: any) => {
    acc[item.id] = item
    return acc
  }, {}),
)

const trialMap = computed(() =>
  trials.value.reduce((acc: Record<number, any>, item: any) => {
    acc[item.id] = item
    return acc
  }, {}),
)

const registrationMap = computed(() =>
  registeredModels.value.reduce((acc: Record<number, any>, item: any) => {
    acc[item.id] = item
    return acc
  }, {}),
)

const versionLabelMap = computed(() => {
  const labels: Record<number, string> = {}
  datasets.value.forEach((dataset) => {
    ;(datasetVersionsMap.value[dataset.id] || []).forEach((version: any) => {
      labels[Number(version.id)] = `${dataset.name} / ${version.version}`
    })
  })
  return labels
})

const registeredArtifactIds = computed(() => new Set(registeredModels.value.map((item) => Number(item.artifact_id))))
const validationVersionOptions = computed(() => datasetVersionsMap.value[selectedValidationDatasetId.value || 0] || [])
const selectedValidationVersion = computed(() =>
  validationVersionOptions.value.find((item) => item.id === selectedValidationVersionId.value) || null,
)

const taskIdByTrial = (trialId?: number | null) => {
  if (!trialId) return undefined
  return trialMap.value[Number(trialId)]?.task_id
}

const taskNameById = (taskId?: number | null) =>
  taskId ? taskMap.value[Number(taskId)]?.name || `任务 #${taskId}` : '-'

const projectNameById = (projectId?: number | null) =>
  projectId ? projectMap.value[Number(projectId)]?.name || `项目 #${projectId}` : '全部项目'

const taskNameByArtifact = (artifact: any) => taskNameById(taskIdByTrial(artifact.trial_id))
const taskNameByRegistration = (registration: any) => taskNameById(taskIdByTrial(registration.trial_id))
const taskNameByRelease = (release: any) => taskNameByRegistration(registrationById(release.model_registration_id))

const registrationById = (registrationId?: number | null) =>
  registrationId ? registrationMap.value[Number(registrationId)] || null : null

const trialLabel = (trialId?: number | null) => {
  if (!trialId) return '-'
  const trial = trialMap.value[Number(trialId)]
  return trial?.exp_no || `Trial ${trialId}`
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

const scoreStatusLabel = (status?: string) => ({
  pending: '排队中',
  queued: '等待调度',
  running: '评分中',
  completed: '已完成',
  failed: '失败',
}[status || ''] || '未评分')

const validationStatusLabel = (status?: string) => ({
  pending: '排队中',
  queued: '等待调度',
  running: '验收中',
  completed: '已完成',
  failed: '失败',
}[status || ''] || '未验收')

const modelStatusTagType = (status?: string) => ({
  testing: 'info',
  verified: 'success',
  deployed: 'warning',
  deprecated: 'danger',
}[status || ''] || 'info')

const releaseStatusTagType = (status?: string) => ({
  pending: 'warning',
  approved: 'success',
  rejected: 'danger',
}[status || ''] || 'info')

const validationVersionLabel = (versionId?: number | null) =>
  versionId ? versionLabelMap.value[Number(versionId)] || `版本 #${versionId}` : '-'

const latestAcceptanceTaskForModel = (registrationId?: number | null) =>
  registrationId ? latestAcceptanceTaskByModel.value[Number(registrationId)] || null : null

const latestAcceptanceMetric = (registrationId: number, keys: string[]) => {
  const task = latestAcceptanceTaskForModel(registrationId)
  if (!task) return null
  const results = validationResultsByTask.value[task.id] || []
  const matched = results.find((item: any) => Number(item.model_registration_id) === Number(registrationId))
  return metricValue(matched?.metrics_json || {}, keys)
}

const canRunValidation = (row: any) =>
  Boolean(selectedProjectId.value && selectedValidationVersionId.value && ['verified', 'deployed'].includes(row.status))

const canSubmitForApproval = (row: any) =>
  row.status === 'verified' && latestAcceptanceTaskForModel(row.id)?.status === 'completed'

const metricValue = (metrics: Record<string, any>, keys: string[]) => {
  for (const key of keys) {
    if (metrics?.[key] !== undefined && metrics?.[key] !== null && metrics?.[key] !== '') {
      return metrics[key]
    }
  }
  return null
}

const pendingArtifacts = computed(() =>
  artifacts.value.filter((item) => {
    const matchesTask = !selectedTaskId.value || taskIdByTrial(item.trial_id) === selectedTaskId.value
    return item.file_type === 'pt' && !registeredArtifactIds.value.has(Number(item.id)) && matchesTask
  }),
)

const filteredModels = computed(() =>
  registeredModels.value.filter((item) => {
    const matchesTask = !selectedTaskId.value || taskIdByTrial(item.trial_id) === selectedTaskId.value
    const matchesStatus = libraryStatusFilter.value === 'all' || item.status === libraryStatusFilter.value
    return matchesTask && matchesStatus
  }),
)

const filteredReleases = computed(() =>
  releases.value.filter((item) => {
    const registration = registrationById(item.model_registration_id)
    const matchesTask = !selectedTaskId.value || taskIdByTrial(registration?.trial_id) === selectedTaskId.value
    const matchesStatus = approvalStatusFilter.value === 'all' || item.status === approvalStatusFilter.value
    return matchesTask && matchesStatus
  }),
)

const pendingReleaseCount = computed(() =>
  releases.value.filter((item) => {
    const registration = registrationById(item.model_registration_id)
    const matchesTask = !selectedTaskId.value || taskIdByTrial(registration?.trial_id) === selectedTaskId.value
    return item.status === 'pending' && matchesTask
  }).length,
)

const acceptanceTasks = computed(() =>
  modelTestTasks.value.filter((item) => {
    const taskKind = String(item.summary_json?.task_kind || '')
    if (taskKind !== 'acceptance') return false
    const registration = registrationById(item.summary_json?.target_registration_id)
    const matchesTask = !selectedTaskId.value || taskIdByTrial(registration?.trial_id) === selectedTaskId.value
    return matchesTask
  }),
)

const latestAcceptanceTaskByModel = computed(() => {
  const mapping: Record<number, any> = {}
  acceptanceTasks.value.forEach((task) => {
    const registrationId = Number(task.summary_json?.target_registration_id || 0)
    if (!registrationId) return
    const current = mapping[registrationId]
    const currentTime = current ? new Date(current.finished_at || current.created_at || 0).getTime() : 0
    const nextTime = new Date(task.finished_at || task.created_at || 0).getTime()
    if (!current || nextTime >= currentTime) {
      mapping[registrationId] = task
    }
  })
  return mapping
})

const validationCandidateModels = computed(() =>
  registeredModels.value.filter((item) => {
    const matchesTask = !selectedTaskId.value || taskIdByTrial(item.trial_id) === selectedTaskId.value
    return matchesTask && item.status !== 'deprecated'
  }),
)

const acceptedModelCount = computed(() =>
  validationCandidateModels.value.filter((item) => latestAcceptanceTaskByModel.value[item.id]?.status === 'completed').length,
)

const selectedModelReleases = computed(() =>
  releases.value.filter((item) => item.model_registration_id === selectedModel.value?.id),
)

const selectedAcceptanceTask = computed(() =>
  acceptanceTasks.value.find((item) => item.id === selectedAcceptanceTaskId.value) || null,
)

const selectedAcceptanceResults = computed(() =>
  selectedAcceptanceTask.value ? validationResultsByTask.value[selectedAcceptanceTask.value.id] || [] : [],
)

const contextItems = computed(() => [
  { label: '当前项目', value: projectNameById(selectedProjectId.value) },
  { label: '当前任务', value: selectedTaskId.value ? taskNameById(selectedTaskId.value) : '全部任务' },
  { label: '待注册产物', value: pendingArtifacts.value.length || 0 },
  { label: '待审批申请', value: pendingReleaseCount.value || 0 },
])

const parseNumber = (value: unknown) => {
  const parsed = Number(value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

const syncRoute = () => {
  const query: Record<string, string> = {
    tab: activeTab.value,
  }
  if (selectedProjectId.value) query.project_id = String(selectedProjectId.value)
  if (selectedTaskId.value) query.task_id = String(selectedTaskId.value)
  if (selectedModel.value?.id && activeTab.value === 'library' && modelDrawerVisible.value) {
    query.model_id = String(selectedModel.value.id)
  }
  if (selectedAcceptanceTaskId.value && activeTab.value === 'validation') query.validation_task_id = String(selectedAcceptanceTaskId.value)
  if (isProjectWorkspaceRoute(route) && selectedProjectId.value) {
    router.replace(buildProjectWorkspaceLocation(selectedProjectId.value, 'models', query))
    return
  }
  router.replace({ path: '/models', query })
}

const normalizeTaskSelection = (preferredTaskId?: number) => {
  if (preferredTaskId && trainingTasks.value.find((item) => item.id === preferredTaskId)) {
    selectedTaskId.value = preferredTaskId
    return
  }
  if (selectedTaskId.value && trainingTasks.value.find((item) => item.id === selectedTaskId.value)) {
    return
  }
  selectedTaskId.value = trainingTasks.value[0]?.id
}

const syncValidationContext = () => {
  const taskDatasetVersionId = selectedTaskId.value ? taskMap.value[selectedTaskId.value]?.dataset_version_id : undefined
  const allVersions = Object.entries(datasetVersionsMap.value).flatMap(([datasetId, versions]) =>
    (versions || []).map((version: any) => ({ ...version, dataset_id: Number(datasetId) })),
  )

  const preferredVersion = taskDatasetVersionId
    ? allVersions.find((item: any) => Number(item.id) === Number(taskDatasetVersionId))
    : null

  if (preferredVersion) {
    selectedValidationDatasetId.value = preferredVersion.dataset_id
    selectedValidationVersionId.value = preferredVersion.id
  } else if (selectedValidationDatasetId.value && validationVersionOptions.value.find((item) => item.id === selectedValidationVersionId.value)) {
    // keep current selection
  } else {
    selectedValidationDatasetId.value = datasets.value[0]?.id
    selectedValidationVersionId.value = (datasetVersionsMap.value[selectedValidationDatasetId.value || 0] || [])[0]?.id
  }

  const hasTest = (selectedValidationVersion.value?.test_images || 0) > 0
  validationSplit.value = hasTest ? 'test' : 'val'
}

const refreshContextData = async (preferredTaskId?: number) => {
  contextLoading.value = true
  validationResultsLoading.value = false
  const currentModelId = selectedModel.value?.id
  try {
    const params = selectedProjectId.value ? { project_id: selectedProjectId.value, page_size: 100 } : { page_size: 100 }
    const [taskResponse, trialResponse, datasetResponse, artifactResponse, registrationResponse, releaseResponse, modelTestResponse] = await Promise.all([
      api.training_tasks.getList(params),
      api.trials.getList(params).catch(() => ({ data: { items: [] } })),
      api.dataset.getList(params),
      api.models.getArtifacts(params),
      api.models.getRegistrations(params),
      api.releases.getList(params),
      api.modelTesting.getTasks(params),
    ])

    trainingTasks.value = taskResponse.data.items || []
    trials.value = trialResponse.data.items || []
    datasets.value = datasetResponse.data.items || []
    artifacts.value = artifactResponse.data.items || []
    registeredModels.value = registrationResponse.data.items || []
    releases.value = releaseResponse.data.items || []
    modelTestTasks.value = modelTestResponse.data.items || []

    const versionResponses = await Promise.all(
      datasets.value.map((dataset) => api.dataset.getVersions(String(dataset.id)).catch(() => ({ data: [] }))),
    )
    const nextVersionMap: Record<number, any[]> = {}
    datasets.value.forEach((dataset, index) => {
      nextVersionMap[dataset.id] = versionResponses[index].data || []
    })
    datasetVersionsMap.value = nextVersionMap

    normalizeTaskSelection(preferredTaskId)
    syncValidationContext()

    const acceptanceRows = (modelTestResponse.data.items || []).filter((item: any) => String(item.summary_json?.task_kind || '') === 'acceptance')
    if (acceptanceRows.length) {
      validationResultsLoading.value = true
      const nextResults: Record<number, any[]> = {}
      const responses = await Promise.all(
        acceptanceRows.map((task: any) => api.modelTesting.getResults(task.id).catch(() => ({ data: [] }))),
      )
      acceptanceRows.forEach((task: any, index: number) => {
        nextResults[task.id] = responses[index].data || []
      })
      validationResultsByTask.value = nextResults
      validationResultsLoading.value = false
    } else {
      validationResultsByTask.value = {}
    }

    if (currentModelId) {
      selectedModel.value = registeredModels.value.find((item) => item.id === currentModelId) || null
    }
    const hasSelectedAcceptanceTask = acceptanceRows.some((item: any) => item.id === selectedAcceptanceTaskId.value)
    selectedAcceptanceTaskId.value = hasSelectedAcceptanceTask ? selectedAcceptanceTaskId.value : acceptanceRows[0]?.id ?? null
  } finally {
    validationResultsLoading.value = false
    contextLoading.value = false
  }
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

const applyRouteState = async () => {
  activeTab.value = route.query.tab === 'registration'
    ? 'registration'
    : route.query.tab === 'approval'
      ? 'approval'
      : route.query.tab === 'validation'
        ? 'validation'
        : 'library'
  selectedProjectId.value = resolveProjectIdFromRoute(route) ?? projects.value[0]?.id
  const preferredTaskId = resolveTaskIdFromRoute(route)
  await refreshContextData(preferredTaskId)

  const requestedModelId = parseNumber(route.query.model_id)
  if (requestedModelId) {
    selectedModel.value = registeredModels.value.find((item) => item.id === requestedModelId) || null
    modelDrawerVisible.value = Boolean(selectedModel.value) && activeTab.value === 'library'
  }
  selectedAcceptanceTaskId.value = parseNumber(route.query.validation_task_id) ?? acceptanceTasks.value[0]?.id ?? null
}

const handleProjectChange = async () => {
  await refreshContextData()
  syncRoute()
}

const handleTaskChange = () => {
  syncValidationContext()
  if (selectedAcceptanceTaskId.value && !acceptanceTasks.value.some((item) => item.id === selectedAcceptanceTaskId.value)) {
    selectedAcceptanceTaskId.value = acceptanceTasks.value[0]?.id ?? null
  }
  syncRoute()
}

const handleTopTabChange = () => {
  if (activeTab.value !== 'library') {
    modelDrawerVisible.value = false
  }
  syncRoute()
}

const handleValidationDatasetChange = () => {
  const nextVersions = validationVersionOptions.value
  selectedValidationVersionId.value = nextVersions[0]?.id
  const hasTest = (nextVersions[0]?.test_images || 0) > 0
  validationSplit.value = hasTest ? 'test' : 'val'
}

const handleValidationVersionChange = () => {
  const hasTest = (selectedValidationVersion.value?.test_images || 0) > 0
  if (validationSplit.value === 'test' && !hasTest) {
    validationSplit.value = 'val'
  }
}

const openRegisterDialog = (artifact: any) => {
  activeArtifact.value = artifact
  registerForm.project_id = artifact.project_id
  registerForm.name = artifact.name.replace(/\.pt$/i, '') || `model-${artifact.id}`
  registerForm.version = `v1.0.${artifact.trial_id}`
  registerForm.tags = []
  registerForm.notes = ''
  registerDialogVisible.value = true
}

const registerModel = async () => {
  if (!activeArtifact.value || !registerForm.name.trim() || !registerForm.version.trim()) {
    ElMessage.warning('请填写完整的模型信息')
    return
  }
  registerSubmitting.value = true
  try {
    const response = await api.models.register({
      project_id: registerForm.project_id,
      artifact_id: activeArtifact.value.id,
      name: registerForm.name.trim(),
      version: registerForm.version.trim(),
      tags: registerForm.tags,
      notes: registerForm.notes,
    })
    registerDialogVisible.value = false
    registeredModels.value = [response.data, ...registeredModels.value]
    selectedModel.value = response.data
    modelDrawerVisible.value = true
    activeTab.value = 'library'
    syncRoute()
    ElMessage.success('模型已注册，已切换到模型库')
  } finally {
    registerSubmitting.value = false
  }
}

const openModelDrawer = (row: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  selectedModel.value = row
  activeTab.value = 'library'
  modelDrawerVisible.value = true
  syncRoute()
}

const selectValidationTask = (taskOrId: any, _column?: any, event?: MouseEvent) => {
  if (shouldIgnoreContainerClick(event)) return
  const nextId = typeof taskOrId === 'number' ? taskOrId : Number(taskOrId?.id || 0)
  selectedAcceptanceTaskId.value = nextId || null
  activeTab.value = 'validation'
  syncRoute()
}

const startValidation = async (row: any) => {
  if (!selectedProjectId.value || !selectedValidationVersionId.value || !canRunValidation(row)) return
  validationSubmittingId.value = row.id
  try {
    const stamp = new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '')
    const response = await api.modelTesting.createTask({
      project_id: selectedProjectId.value,
      dataset_version_id: selectedValidationVersionId.value,
      evaluation_split: validationSplit.value,
      name: `验收-${row.name}-${stamp}`,
      model_registration_ids: [row.id],
      task_kind: 'acceptance',
      target_registration_id: row.id,
    })
    ElMessage.success('综合测试验收任务已提交')
    await refreshContextData(selectedTaskId.value)
    selectedAcceptanceTaskId.value = response.data.id
    activeTab.value = 'validation'
    syncRoute()
  } finally {
    validationSubmittingId.value = null
  }
}

const openValidationTab = (row?: any) => {
  if (row) {
    selectedModel.value = row
    const latestTask = latestAcceptanceTaskForModel(row.id)
    selectedAcceptanceTaskId.value = latestTask?.id || null
  }
  activeTab.value = 'validation'
  modelDrawerVisible.value = false
  syncRoute()
}

const createScore = async (row: any) => {
  scoreSubmittingId.value = row.id
  try {
    const response = await api.models.createScore(row.id)
    ElMessage.success(response.data?.status === 'completed' ? '模型评分已完成' : '评分任务已提交，系统会自动调度')
    await refreshContextData(selectedTaskId.value)
  } finally {
    scoreSubmittingId.value = null
  }
}

const updateModelStatus = async (row: any, status: 'verified' | 'deprecated') => {
  await api.models.updateStatus(row.id, { status })
  ElMessage.success(`模型状态已更新为 ${status}`)
  await refreshContextData(selectedTaskId.value)
  selectedModel.value = registeredModels.value.find((item) => item.id === row.id) || null
}

const openReleaseDialog = (row: any) => {
  if (!canSubmitForApproval(row)) {
    ElMessage.warning('请先完成综合测试验收，再提交上线审核')
    return
  }
  releaseModel.value = row
  releaseForm.version = row.version
  releaseForm.notes = row.notes || ''
  releaseForm.model_label = `${row.name} / ${row.version}`
  releaseDialogVisible.value = true
}

const submitRelease = async () => {
  if (!releaseModel.value) return
  releaseSubmitting.value = true
  try {
    const response = await api.releases.create({
      project_id: releaseModel.value.project_id,
      model_registration_id: releaseModel.value.id,
      version: releaseForm.version.trim() || releaseModel.value.version,
      notes: releaseForm.notes,
    })
    releases.value = [response.data, ...releases.value]
    releaseDialogVisible.value = false
    activeTab.value = 'approval'
    syncRoute()
    ElMessage.success('上线审核申请已提交，已切换到上线审核')
  } finally {
    releaseSubmitting.value = false
  }
}

const approveRelease = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认通过申请单 #${row.id} 吗？`, '审批确认', { type: 'warning' })
  } catch {
    return
  }
  releaseActionId.value = row.id
  releaseActionType.value = 'approve'
  try {
    await api.releases.approve(String(row.id), { review_notes: 'Approved in model center' })
    ElMessage.success('审批通过')
    await refreshContextData(selectedTaskId.value)
  } finally {
    releaseActionId.value = null
    releaseActionType.value = ''
  }
}

const rejectRelease = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认驳回申请单 #${row.id} 吗？`, '审批确认', { type: 'warning' })
  } catch {
    return
  }
  releaseActionId.value = row.id
  releaseActionType.value = 'reject'
  try {
    await api.releases.reject(String(row.id), { review_notes: 'Rejected in model center' })
    ElMessage.success('审批已驳回')
    await refreshContextData(selectedTaskId.value)
  } finally {
    releaseActionId.value = null
    releaseActionType.value = ''
  }
}

const jumpToModel = (registrationId: number) => {
  const model = registrationById(registrationId)
  if (!model) return
  selectedModel.value = model
  activeTab.value = 'library'
  modelDrawerVisible.value = true
  syncRoute()
}

const openTraining = (projectId = selectedProjectId.value, taskId = selectedTaskId.value) => {
  if (!projectId) return
  router.push(buildProjectTrainingCenterLocation(projectId, taskId ? { task_id: taskId } : undefined))
}

const openEvaluation = () => {
  if (!selectedProjectId.value) return
  router.push(buildProjectWorkspaceLocation(selectedProjectId.value, 'evaluations', selectedTaskId.value ? { task_id: selectedTaskId.value } : undefined))
}

const openProjectDetail = () => {
  if (!selectedProjectId.value) return
  router.push(buildProjectWorkspaceLocation(selectedProjectId.value, 'overview'))
}

watch(validationSplitOptions, (options) => {
  if (!options.find((item) => item.value === validationSplit.value)) {
    validationSplit.value = (options[0]?.value || 'val') as 'test' | 'val'
  }
})

watch(modelDrawerVisible, (visible) => {
  if (!visible && selectedModel.value) {
    selectedModel.value = null
    syncRoute()
  }
})

watch(
  () => route.fullPath,
  async () => {
    if (!initialized.value) return
    const isModelRoute = route.path === '/models' || route.meta.workspaceSection === 'models'
    if (!isModelRoute) return
    await applyRouteState()
  },
)

onMounted(async () => {
  await loadProjects()
  await applyRouteState()
  initialized.value = true
})
</script>

<style scoped>
.mt-16 {
  margin-top: 16px;
}

.mb-16 {
  margin-bottom: 16px;
}

.page-actions,
.drawer-actions,
.toolbar-row,
.toolbar-group {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.page-actions {
  justify-content: flex-end;
}

.context-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(220px, 1.4fr)) repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.context-grid__item {
  margin-bottom: 0;
}

.context-card,
.summary-card {
  padding: 16px 18px;
  border-radius: 16px;
  border: 1px solid #243140;
  background: #111827;
  color: #e5eef9;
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
  color: #f8fafc;
  line-height: 1.4;
}

.toolbar-row {
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.toolbar-row--stack {
  align-items: flex-start;
}

.toolbar-label,
.hint-text {
  color: #8ba0b8;
}

.toolbar-label {
  font-size: 13px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.drawer-body {
  padding-bottom: 24px;
}

@media (max-width: 1280px) {
  .context-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 768px) {
  .context-grid,
  .summary-grid {
    grid-template-columns: 1fr;
  }

  .toolbar-row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
