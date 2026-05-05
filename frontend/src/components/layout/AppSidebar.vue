<template>
  <aside class="app-sidebar">
    <div class="app-sidebar__brand">
      <div class="app-sidebar__eyebrow">AutoTrain Workflow</div>
      <strong class="app-sidebar__title">业务主线导航</strong>
      <span class="app-sidebar__hint">先进入项目和任务，再完成数据准备、训练、注册、评测和审核。</span>
    </div>

    <div class="sidebar-groups">
      <section v-for="group in navGroups" :key="group.title" class="nav-group">
        <header>{{ group.title }}</header>
        <RouterLink
          v-for="item in group.items"
          :key="item.key"
          class="nav-item"
          :class="{ 'is-active': isActive(item.key) }"
          :to="item.to"
        >
          <div class="nav-item__icon">
            <el-icon>
              <component :is="item.icon" />
            </el-icon>
          </div>
          <div class="nav-item__body">
            <strong>{{ item.label }}</strong>
            <span>{{ item.description }}</span>
          </div>
        </RouterLink>
      </section>
    </div>

    <div class="sidebar-footer surface-card">
      <div class="sidebar-footer__title">推荐路径</div>
      <p>项目 -> 任务 -> 数据集版本 -> 训练 Trial -> 注册模型 -> 评测与审核。</p>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import {
  Cpu,
  Folder,
  House,
  Monitor,
  Setting,
  DataAnalysis,
  Files,
  MagicStick,
  SetUp,
  TrendCharts,
} from '@element-plus/icons-vue'
import { buildProjectWorkspaceLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute } from '@/utils/projectRoutes'

const route = useRoute()
const authStore = useAuthStore()

const navGroups = computed(() => {
  const projectId = resolveProjectIdFromRoute(route)
  const inWorkspace = isProjectWorkspaceRoute(route) && Boolean(projectId)
  const groups: Array<{ title: string; items: Array<any> }> = [
    {
      title: '平台入口',
      items: [
        { key: 'workspace', label: '工作台', description: '查看平台待办与业务主线', to: '/', icon: House },
        { key: 'projects', label: '项目', description: '以项目为入口进入数据、训练和模型流转', to: '/projects', icon: Folder },
        { key: 'datasets', label: '数据中心', description: '按项目分类查看数据集、版本、QC 和详细统计', to: '/datasets', icon: Files },
        { key: 'training', label: '训练中心', description: '按训练项目分类查看任务、计划、Trial 和指标', to: '/training', icon: Cpu },
      ],
    },
  ]

  if (inWorkspace && projectId) {
    groups.push({
      title: '项目空间',
      items: [
        { key: 'project-overview', label: '概览', description: '目标、进展、最近产出', to: buildProjectWorkspaceLocation(projectId, 'overview'), icon: DataAnalysis },
        { key: 'project-evaluations', label: '评估', description: '测试、对比、报告与样例分析', to: buildProjectWorkspaceLocation(projectId, 'evaluations'), icon: TrendCharts },
        { key: 'project-models', label: '模型', description: '注册模型、验收和审批流转', to: buildProjectWorkspaceLocation(projectId, 'models'), icon: MagicStick },
        { key: 'project-deployments', label: '部署', description: '服务实例、回滚和运行状态', to: buildProjectWorkspaceLocation(projectId, 'deployments'), icon: SetUp },
        { key: 'project-monitoring', label: '监控', description: '训练、评估、部署日志与告警', to: buildProjectWorkspaceLocation(projectId, 'monitoring'), icon: Monitor },
        { key: 'project-settings', label: '设置', description: '项目配置、默认资源和策略', to: buildProjectWorkspaceLocation(projectId, 'settings'), icon: Setting },
      ],
    })
  }

  if (authStore.isAdmin) {
    groups.push({
      title: '系统',
      items: [
        { key: 'system-monitoring', label: '资源监控', description: '查看 CPU、内存、GPU 和存储吞吐', to: '/system/monitoring', icon: Monitor },
        { key: 'system', label: '系统设置', description: '配置 LLM 供应商、平台全局参数', to: '/system', icon: Setting },
      ],
    })
  }

  return groups
})

const activeKey = computed(() => {
  if (route.path === '/' || route.path.startsWith('/workspace')) return 'workspace'
  if (route.path === '/projects') return 'projects'
  if (route.path.startsWith('/datasets')) return 'datasets'
  if (route.path.startsWith('/training')) return 'training'
  if (route.path.startsWith('/projects/') && route.meta.workspaceSection) return `project-${String(route.meta.workspaceSection)}`
  if (route.path.startsWith('/projects')) return 'projects'
  if (route.path.startsWith('/system/monitoring')) return 'system-monitoring'
  if (route.path.startsWith('/system')) return 'system'
  return 'workspace'
})

const isActive = (key: string) => activeKey.value === key
</script>

<style scoped>
.app-sidebar {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100vh;
  padding: 22px 16px 18px;
  border-right: 1px solid rgba(15, 23, 42, 0.06);
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.95), rgba(248, 251, 255, 0.92)),
    #f3f6fb;
}

.app-sidebar__brand {
  padding: 6px 10px 2px;
}

.app-sidebar__eyebrow {
  margin-bottom: 8px;
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: #155eef;
}

.app-sidebar__title {
  display: block;
  font-size: 22px;
  line-height: 1.2;
  color: #10233f;
}

.app-sidebar__hint {
  display: block;
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.6;
  color: #55657d;
}

.sidebar-groups {
  display: grid;
  gap: 18px;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}

.nav-group {
  display: grid;
  gap: 10px;
}

.nav-group > header {
  padding: 0 10px;
  color: #7d8ba1;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.nav-item {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 12px;
  align-items: start;
  padding: 14px 14px 14px 12px;
  border: 1px solid transparent;
  border-radius: 18px;
  color: #10233f;
  transition:
    transform 150ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 150ms cubic-bezier(0.16, 1, 0.3, 1),
    background-color 150ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 150ms cubic-bezier(0.16, 1, 0.3, 1);
}

.nav-item:hover,
.nav-item.is-active {
  transform: translateX(2px);
  border-color: rgba(21, 94, 239, 0.12);
  background: rgba(255, 255, 255, 0.8);
  box-shadow: 0 10px 24px rgba(16, 35, 63, 0.06);
}

.nav-item__icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 14px;
  background: rgba(21, 94, 239, 0.08);
  color: #155eef;
}

.nav-item.is-active .nav-item__icon {
  background: linear-gradient(135deg, #155eef, #2c72ff);
  color: #ffffff;
}

.nav-item__body {
  min-width: 0;
}

.nav-item__body strong {
  display: block;
  margin-bottom: 4px;
  font-size: 15px;
  line-height: 1.35;
}

.nav-item__body span {
  display: block;
  color: #55657d;
  font-size: 12px;
  line-height: 1.55;
}

.sidebar-footer {
  padding: 14px 16px;
}

.sidebar-footer__title {
  margin-bottom: 6px;
  color: #10233f;
  font-size: 13px;
  font-weight: 600;
}

.sidebar-footer p {
  margin: 0;
  color: #55657d;
  font-size: 12px;
  line-height: 1.6;
}

@media (max-width: 1024px) {
  .app-sidebar {
    position: static;
    height: auto;
    padding: 16px;
    border-right: 0;
    border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  }

  .sidebar-groups {
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  }

  .sidebar-footer {
    display: none;
  }
}
</style>
