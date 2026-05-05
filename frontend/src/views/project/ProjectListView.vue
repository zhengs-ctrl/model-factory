<template>
  <div class="project-list-view">
    <PageHeader
      eyebrow="Projects"
      title="项目中心"
      subtitle="项目是整个训练业务的主入口"
      description="统一从项目进入任务、数据集、训练、模型流转和项目排行榜。这样用户始终知道自己在哪个项目里操作，而不是在多个孤立页面之间跳转。"
    >
      <template #actions>
        <el-button type="primary" @click="dialogVisible = true">新建项目</el-button>
      </template>
    </PageHeader>

    <WorkflowContextPanel
      eyebrow="Projects"
      title="推荐先选项目，再进入任务与训练计划"
      description="项目中心只做三件事：承接业务对象、帮助进入具体任务、汇总项目级结果。数据集、训练、模型和评测仍在对应中心完成，但都从这里带着项目上下文进入。"
      :items="projectSummaryItems"
    >
      <el-button type="primary" @click="dialogVisible = true">创建新项目</el-button>
      <el-button @click="router.push('/projects')">刷新项目列表</el-button>
    </WorkflowContextPanel>

    <el-row :gutter="16">
      <el-col :xs="24" :xl="16">
        <SectionPanel title="项目列表" :loading="loading">
          <el-table :data="projects" empty-text="暂无项目">
            <el-table-column prop="name" label="项目名称" min-width="180" />
            <el-table-column prop="task_type" label="任务类型" width="140" />
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag :type="row.status === 'active' ? 'success' : 'info'" effect="plain">{{ row.status }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="类别数" width="100">
              <template #default="{ row }">{{ (row.categories || []).length }}</template>
            </el-table-column>
            <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
            <el-table-column label="更新时间" min-width="180">
              <template #default="{ row }">{{ formatDateTime(row.updated_at) }}</template>
            </el-table-column>
            <el-table-column width="320" fixed="right">
              <template #default="{ row }">
                <el-button text type="primary" @click="router.push(buildProjectWorkspaceLocation(row.id, 'overview'))">进入项目</el-button>
                <el-button text @click="router.push(buildProjectDatasetCenterLocation(row.id))">数据中心</el-button>
                <el-button text @click="router.push(buildProjectTrainingCenterLocation(row.id))">训练</el-button>
                <el-button text type="danger" @click="archiveProject(row.id)">归档</el-button>
              </template>
            </el-table-column>
          </el-table>
        </SectionPanel>
      </el-col>

      <el-col :xs="24" :xl="8">
        <SectionPanel title="项目进入后你会做什么">
          <div class="project-steps">
            <div class="project-step">
              <span class="project-step__index">01</span>
              <div>
                <strong>先确认任务与默认基础模型</strong>
                <p>从项目详情页或训练中心进入具体任务，固定当前任务的数据版本和基础模型。</p>
              </div>
            </div>
            <div class="project-step">
              <span class="project-step__index">02</span>
              <div>
                <strong>在训练中心完成 Trial 迭代</strong>
                <p>计划、Trial、自动调优、实验对比和训练报告都聚焦在任务内完成。</p>
              </div>
            </div>
            <div class="project-step">
              <span class="project-step__index">03</span>
              <div>
                <strong>把最佳结果送入模型流转</strong>
                <p>训练产物注册为模型后，再去评测、验收和审核，避免功能阶段错位。</p>
              </div>
            </div>
          </div>
        </SectionPanel>

        <SectionPanel title="标准项目结构" class="mt-16">
          <div class="structure-card">
            <div class="structure-card__row">
              <span>项目</span>
              <strong>业务对象与排行汇总</strong>
            </div>
            <div class="structure-card__row">
              <span>任务</span>
              <strong>同一数据集与基础模型的持续迭代</strong>
            </div>
            <div class="structure-card__row">
              <span>计划</span>
              <strong>单次训练策略或自动调优轮次</strong>
            </div>
            <div class="structure-card__row">
              <span>Trial</span>
              <strong>实际运行结果、日志与指标</strong>
            </div>
          </div>
        </SectionPanel>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" title="新建项目" width="520px">
      <el-form label-position="top">
        <el-form-item label="项目名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="form.task_type" style="width: 100%">
            <el-option label="Detection" value="Detection" />
            <el-option label="Segmentation" value="Segmentation" />
            <el-option label="Classification" value="Classification" />
          </el-select>
        </el-form-item>
        <el-form-item label="类别">
          <el-select v-model="form.categories" multiple allow-create default-first-option style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="4" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="createProject">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api } from '@/api'
import PageHeader from '@/components/common/PageHeader.vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import WorkflowContextPanel from '@/components/common/WorkflowContextPanel.vue'
import { formatDateTime } from '@/utils/format'
import { buildProjectDatasetCenterLocation, buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation } from '@/utils/projectRoutes'

const router = useRouter()
const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const projects = ref<any[]>([])
const form = reactive({
  name: '',
  description: '',
  task_type: 'Detection',
  categories: [] as string[],
})

const projectSummaryItems = computed(() => [
  { label: '项目总数', value: projects.value.length },
  { label: '活跃项目', value: projects.value.filter((item) => item.status === 'active').length },
  { label: '检测项目', value: projects.value.filter((item) => item.task_type === 'Detection').length },
  { label: '最近更新时间', value: projects.value[0]?.updated_at ? formatDateTime(projects.value[0].updated_at) : '-' },
])

const resetForm = () => {
  form.name = ''
  form.description = ''
  form.task_type = 'Detection'
  form.categories = []
}

const loadProjects = async () => {
  loading.value = true
  try {
    const response = await api.project.getList({ page_size: 100 })
    projects.value = response.data.items
  } finally {
    loading.value = false
  }
}

const createProject = async () => {
  if (!form.name.trim()) {
    ElMessage.warning('请输入项目名称')
    return
  }
  submitting.value = true
  try {
    await api.project.create({ ...form })
    dialogVisible.value = false
    resetForm()
    await loadProjects()
    ElMessage.success('项目已创建')
  } finally {
    submitting.value = false
  }
}

const archiveProject = async (projectId: number) => {
  await api.project.delete(String(projectId))
  await loadProjects()
  ElMessage.success('项目已归档')
}

onMounted(loadProjects)
</script>

<style scoped>
.project-steps {
  display: grid;
  gap: 14px;
}

.project-step {
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr);
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}

.project-step:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.project-step__index {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 12px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
  font-size: 12px;
  font-weight: 700;
}

.project-step strong {
  display: block;
  margin-bottom: 6px;
  color: #10233f;
}

.project-step p {
  margin: 0;
  color: #55657d;
  line-height: 1.65;
}

.structure-card {
  display: grid;
  gap: 12px;
}

.structure-card__row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 14px;
  border-radius: 14px;
  background: rgba(238, 243, 249, 0.7);
}

.structure-card__row span {
  color: #7d8ba1;
  font-size: 13px;
}

.structure-card__row strong {
  color: #10233f;
  font-size: 13px;
  text-align: right;
}
</style>
