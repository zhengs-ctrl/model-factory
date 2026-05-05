<template>
  <div class="project-workspace-layout">
    <section class="workspace-hero surface-card">
      <div class="workspace-hero__main">
        <div class="workspace-hero__eyebrow">Project Workspace</div>
        <div class="workspace-hero__title-row">
          <h1>{{ project?.name || `项目 #${projectId}` }}</h1>
          <el-tag :type="project?.status === 'active' ? 'success' : 'info'" effect="plain">
            {{ project?.status || 'unknown' }}
          </el-tag>
        </div>
        <p class="workspace-hero__description">
          {{ project?.description || '围绕当前项目统一承接数据、训练、评估、模型和后续交付动作。' }}
        </p>
      </div>

      <div class="workspace-hero__meta">
        <div class="workspace-chip">
          <span>项目编码</span>
          <strong>{{ project?.code || `P-${projectId}` }}</strong>
        </div>
        <div class="workspace-chip">
          <span>任务类型</span>
          <strong>{{ project?.task_type || '-' }}</strong>
        </div>
        <div class="workspace-chip">
          <span>负责人</span>
          <strong>{{ project?.owner_name || project?.owner || '-' }}</strong>
        </div>
        <div class="workspace-chip">
          <span>默认框架</span>
          <strong>{{ project?.default_framework || 'YOLO26' }}</strong>
        </div>
      </div>
    </section>

    <nav class="workspace-tabs">
      <RouterLink
        v-for="item in workspaceTabs"
        :key="item.key"
        class="workspace-tab"
        :class="{ 'is-active': activeSection === item.key }"
        :to="item.to"
      >
        <span class="workspace-tab__label">{{ item.label }}</span>
        <span class="workspace-tab__hint">{{ item.hint }}</span>
      </RouterLink>
    </nav>

    <div class="workspace-view">
      <RouterView />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { api } from '@/api'
import { buildProjectWorkspaceLocation, resolveProjectIdFromRoute } from '@/utils/projectRoutes'

const route = useRoute()
const project = ref<any | null>(null)

const projectId = computed(() => resolveProjectIdFromRoute(route) || 0)
const activeSection = computed(() => String(route.meta.workspaceSection || 'overview'))

const workspaceTabs = computed(() => {
  if (!projectId.value) return []
  return [
    { key: 'overview', label: '概览', hint: '项目目标与进展', to: buildProjectWorkspaceLocation(projectId.value, 'overview') },
    { key: 'evaluations', label: '评估', hint: '测试与对比', to: buildProjectWorkspaceLocation(projectId.value, 'evaluations') },
    { key: 'models', label: '模型', hint: '注册与流转', to: buildProjectWorkspaceLocation(projectId.value, 'models') },
    { key: 'deployments', label: '部署', hint: '实例与发布', to: buildProjectWorkspaceLocation(projectId.value, 'deployments') },
    { key: 'applications', label: '应用', hint: '业务编排', to: buildProjectWorkspaceLocation(projectId.value, 'applications') },
    { key: 'monitoring', label: '监控', hint: '日志与告警', to: buildProjectWorkspaceLocation(projectId.value, 'monitoring') },
    { key: 'settings', label: '设置', hint: '项目配置', to: buildProjectWorkspaceLocation(projectId.value, 'settings') },
  ]
})

const loadProject = async () => {
  if (!projectId.value) {
    project.value = null
    return
  }
  try {
    const response = await api.project.getDetail(String(projectId.value))
    project.value = response.data
  } catch {
    project.value = null
  }
}

watch(() => projectId.value, () => {
  loadProject().catch(() => undefined)
}, { immediate: true })

onMounted(() => {
  loadProject().catch(() => undefined)
})
</script>

<style scoped>
.project-workspace-layout {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.workspace-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.6fr) minmax(320px, 1fr);
  gap: 18px;
  padding: 22px;
  border-radius: 28px;
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.96), rgba(245, 249, 255, 0.92)),
    #ffffff;
}

.workspace-hero__eyebrow {
  margin-bottom: 8px;
  color: #155eef;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.workspace-hero__title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.workspace-hero__title-row h1 {
  margin: 0;
  color: #10233f;
  font-size: 32px;
  line-height: 1.1;
}

.workspace-hero__description {
  max-width: 760px;
  margin: 12px 0 0;
  color: #55657d;
  line-height: 1.7;
}

.workspace-hero__meta {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.workspace-chip {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(238, 243, 249, 0.74);
}

.workspace-chip span {
  display: block;
  margin-bottom: 6px;
  color: #7d8ba1;
  font-size: 12px;
}

.workspace-chip strong {
  color: #10233f;
  font-size: 15px;
}

.workspace-tabs {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
}

.workspace-tab {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 16px;
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.88);
  color: #10233f;
  transition: transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
}

.workspace-tab:hover,
.workspace-tab.is-active {
  transform: translateY(-1px);
  border-color: rgba(21, 94, 239, 0.2);
  box-shadow: 0 16px 30px rgba(16, 35, 63, 0.08);
}

.workspace-tab.is-active {
  background: linear-gradient(135deg, rgba(21, 94, 239, 0.1), rgba(44, 114, 255, 0.04));
}

.workspace-tab__label {
  font-size: 14px;
  font-weight: 700;
}

.workspace-tab__hint {
  color: #7d8ba1;
  font-size: 12px;
  line-height: 1.45;
}

.workspace-view {
  min-width: 0;
}

@media (max-width: 1360px) {
  .workspace-tabs {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 1024px) {
  .workspace-hero {
    grid-template-columns: 1fr;
  }

  .workspace-hero__meta {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 720px) {
  .workspace-tabs,
  .workspace-hero__meta {
    grid-template-columns: 1fr;
  }

  .workspace-hero__title-row h1 {
    font-size: 26px;
  }
}
</style>
