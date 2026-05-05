<template>
  <header class="app-header glass-panel">
    <div class="header-main">
      <div class="header-crumbs">
        <span>{{ currentGroup }}</span>
        <span>/</span>
        <span>{{ currentStage }}</span>
      </div>
      <div class="brand" @click="router.push('/')">
        <div class="brand-mark">AF</div>
        <div>
          <div class="brand-title">{{ currentTitle }}</div>
          <div class="brand-subtitle">{{ currentHint }}</div>
        </div>
      </div>
    </div>

    <div class="header-actions">
      <div class="context-chips">
        <span class="chip">{{ authStore.user?.role || 'user' }}</span>
        <span v-if="projectContext" class="chip chip-soft">{{ projectContext }}</span>
        <span v-if="taskContext" class="chip chip-soft">{{ taskContext }}</span>
        <span v-if="tabContext" class="chip chip-soft">{{ tabContext }}</span>
      </div>

      <div class="user-card">
        <div class="user-card__avatar">{{ userInitial }}</div>
        <div class="user-card__meta">
          <strong>{{ authStore.user?.username || '用户' }}</strong>
          <span>围绕当前项目阶段继续操作</span>
        </div>
      </div>

      <el-button plain @click="openProjectWorkspace">{{ inProjectWorkspace ? '项目空间' : '项目' }}</el-button>
      <el-button plain @click="openProjectTraining">{{ inProjectWorkspace ? '项目训练' : '训练' }}</el-button>
      <el-button type="danger" plain @click="handleLogout">退出</el-button>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, isProjectWorkspaceRoute, resolveProjectIdFromRoute, resolveTaskIdFromRoute } from '@/utils/projectRoutes'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const routeStageMap = [
  { match: (path: string) => path === '/' || path.startsWith('/workspace'), group: '业务主线', stage: '工作台', hint: '按项目主线推进数据准备、训练、注册、评测和交付' },
  { match: (path: string) => path.startsWith('/projects'), group: '业务主线', stage: '项目中心', hint: '围绕项目统一承接数据、训练和模型流转' },
  { match: (path: string) => path.startsWith('/datasets'), group: '业务主线', stage: '数据中心', hint: '按项目查看数据集、版本、QC 和详细统计，再继续进入训练任务' },
  { match: (path: string) => path.startsWith('/training'), group: '业务主线', stage: '训练中心', hint: '在任务内管理计划、 Trial、自动调优和训练报告' },
  { match: (path: string) => path.startsWith('/models'), group: '业务主线', stage: '模型中心', hint: '训练产物先注册，再进入综合验收与审核流转' },
  { match: (path: string) => path.startsWith('/model-testing') || path.startsWith('/analysis'), group: '评估与发布', stage: '模型评测', hint: '对已注册模型做批量评测、单图试用和对比' },
  { match: (path: string) => path.startsWith('/releases'), group: '评估与发布', stage: '模型审核', hint: '承接评测后的模型申请，完成发布前审核门禁' },
  { match: (path: string) => path.startsWith('/system'), group: '系统', stage: '系统中心', hint: '统一管理资源监控和 LLM 供应商配置' },
]

const currentStageInfo = computed(() => routeStageMap.find((item) => item.match(route.path)) ?? routeStageMap[0])
const currentGroup = computed(() => String(route.meta.navGroup || currentStageInfo.value.group))
const currentStage = computed(() => String(route.meta.navStage || currentStageInfo.value.stage))
const currentHint = computed(() => currentStageInfo.value.hint)
const currentTitle = computed(() => String(route.meta.title || 'AutoTrain 模型工厂'))
const projectContext = computed(() => {
  const value = resolveProjectIdFromRoute(route)
  return value ? `项目 ${value}` : ''
})
const taskContext = computed(() => {
  const value = resolveTaskIdFromRoute(route)
  return value ? `任务 ${value}` : ''
})
const tabContext = computed(() => {
  const value = route.query.tab
  return value ? `视图 ${String(value)}` : ''
})
const userInitial = computed(() => String(authStore.user?.username || 'U').slice(0, 1).toUpperCase())
const inProjectWorkspace = computed(() => isProjectWorkspaceRoute(route))

const openProjectWorkspace = () => {
  const projectId = resolveProjectIdFromRoute(route)
  if (projectId) {
    router.push(buildProjectWorkspaceLocation(projectId, 'overview'))
    return
  }
  router.push('/projects')
}

const openProjectTraining = () => {
  const projectId = resolveProjectIdFromRoute(route)
  if (projectId) {
    router.push(buildProjectTrainingCenterLocation(projectId))
    return
  }
  router.push('/training')
}

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定退出当前账号？', '退出登录', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
    authStore.logout()
    router.push('/login')
  } catch {
    // ignore cancel
  }
}
</script>

<style scoped>
.app-header {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  min-height: 92px;
  padding: 18px 22px;
  border-radius: 24px;
}

.header-main {
  min-width: 0;
}

.header-crumbs {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 10px;
  color: #7d8ba1;
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.brand {
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
}

.brand-mark {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  border-radius: 16px;
  background: linear-gradient(135deg, #155eef, #2c72ff);
  color: #ffffff;
  font-weight: 700;
  box-shadow: 0 18px 32px rgba(21, 94, 239, 0.18);
}

.brand-title {
  font-size: 24px;
  font-weight: 600;
  line-height: 1.2;
  color: #10233f;
}

.brand-subtitle {
  margin-top: 4px;
  color: #55657d;
  font-size: 14px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.context-chips {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.chip-soft {
  color: #55657d;
  background: rgba(15, 23, 42, 0.04);
  border-color: rgba(15, 23, 42, 0.06);
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: 16px;
  background: rgba(238, 243, 249, 0.8);
}

.user-card__avatar {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  border-radius: 12px;
  background: #ffffff;
  color: #155eef;
  font-weight: 700;
}

.user-card__meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.user-card__meta strong {
  color: #10233f;
  font-size: 14px;
}

.user-card__meta span {
  color: #7d8ba1;
  font-size: 12px;
}

@media (max-width: 1180px) {
  .app-header {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions {
    justify-content: flex-start;
  }
}

@media (max-width: 640px) {
  .brand-title {
    font-size: 20px;
  }

  .user-card__meta span {
    display: none;
  }
}
</style>
