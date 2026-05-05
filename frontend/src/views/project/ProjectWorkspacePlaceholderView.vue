<template>
  <div class="workspace-placeholder surface-card">
    <div class="workspace-placeholder__eyebrow">Project Workspace</div>
    <h2>{{ title }}</h2>
    <p>{{ description }}</p>

    <div class="workspace-placeholder__actions">
      <template v-if="projectId">
        <el-button type="primary" @click="router.push(buildProjectWorkspaceLocation(projectId, 'overview'))">
          返回项目概览
        </el-button>
        <el-button @click="router.push(buildProjectTrainingCenterLocation(projectId))">
          查看训练中心
        </el-button>
        <el-button @click="router.push(buildProjectWorkspaceLocation(projectId, 'models'))">
          查看模型中心
        </el-button>
      </template>
      <template v-else>
        <el-button type="primary" @click="router.push('/projects')">进入项目列表</el-button>
        <el-button @click="router.push('/')">返回工作台</el-button>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { buildProjectTrainingCenterLocation, buildProjectWorkspaceLocation, resolveProjectIdFromRoute } from '@/utils/projectRoutes'

const route = useRoute()
const router = useRouter()

const projectId = computed(() => resolveProjectIdFromRoute(route) || 0)
const title = computed(() => String(route.meta.workspaceTitle || route.meta.title || '项目空间模块'))
const description = computed(() =>
  String(route.meta.workspaceDescription || '当前模块将在项目空间下承接对应业务能力。'),
)
</script>

<style scoped>
.workspace-placeholder {
  padding: 28px;
  border-radius: 24px;
}

.workspace-placeholder__eyebrow {
  margin-bottom: 10px;
  color: #155eef;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.workspace-placeholder h2 {
  margin: 0 0 10px;
  color: #10233f;
  font-size: 28px;
}

.workspace-placeholder p {
  max-width: 760px;
  margin: 0;
  color: #55657d;
  line-height: 1.7;
}

.workspace-placeholder__actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-top: 20px;
}
</style>
