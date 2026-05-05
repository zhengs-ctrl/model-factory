<template>
  <el-container class="app-shell">
    <!-- 侧边栏 -->
    <el-aside
      :width="sidebarWidth"
      class="app-shell__aside"
      :class="{ 'app-shell__aside--collapsed': isCollapsed }"
    >
      <div class="app-shell__logo">
        <el-icon :size="28" color="#00d4ff">
          <Operation />
        </el-icon>
        <span v-if="!isCollapsed" class="app-shell__logo-text">
          AutoTrain
        </span>
      </div>

      <el-menu
        :default-active="activeMenu"
        :collapse="isCollapsed"
        :router="true"
        class="app-shell__menu"
        background-color="#0f1419"
        text-color="#a8abb2"
        active-text-color="#00d4ff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Odometer /></el-icon>
          <template #title>工作台</template>
        </el-menu-item>

        <el-menu-item index="/projects">
          <el-icon><FolderOpened /></el-icon>
          <template #title>项目</template>
        </el-menu-item>

        <el-menu-item index="/datasets">
          <el-icon><Document /></el-icon>
          <template #title>数据集</template>
        </el-menu-item>

        <el-menu-item index="/training/plans">
          <el-icon><MagicStick /></el-icon>
          <template #title>训练计划</template>
        </el-menu-item>
      </el-menu>

      <div class="app-shell__footer">
        <el-tooltip content="折叠/展开" placement="right">
          <el-icon
            :size="20"
            color="#a8abb2"
            class="app-shell__collapse-btn"
            @click="toggleCollapse"
          >
            <component :is="isCollapsed ? Expand : Fold" />
          </el-icon>
        </el-tooltip>
      </div>
    </el-aside>

    <!-- 主内容区 -->
    <el-container class="app-shell__main">
      <!-- 顶部栏 -->
      <el-header height="60px" class="app-shell__header">
        <div class="app-shell__breadcrumb">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">
              首页
            </el-breadcrumb-item>
            <el-breadcrumb-item
              v-for="item in breadcrumbs"
              :key="item.path"
              :to="item.path"
            >
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="app-shell__header-right">
          <el-tooltip content="系统健康">
            <el-badge :is-dot="hasHealthAlert" class="app-shell__health">
              <el-icon :size="18" color="#a8abb2">
                <component :is="healthIcon" />
              </el-icon>
            </el-badge>
          </el-tooltip>

          <el-tooltip content="通知">
            <el-badge :value="notificationCount" :max="99" class="app-shell__notification">
              <el-icon :size="18" color="#a8abb2">
                <Bell />
              </el-icon>
            </el-badge>
          </el-tooltip>

          <el-dropdown>
            <div class="app-shell__user">
              <el-avatar :size="32" src="/avatar.png">
                {{ userInitial }}
              </el-avatar>
              <span class="app-shell__username">{{ username }}</span>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item>个人中心</el-dropdown-item>
                <el-dropdown-item>设置</el-dropdown-item>
                <el-dropdown-item divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 页面内容 -->
      <el-main class="app-shell__content">
        <slot />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Operation,
  Odometer,
  FolderOpened,
  Document,
  MagicStick,
  Expand,
  Fold,
  Bell,
  SuccessFilled,
  WarningFilled,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const isCollapsed = ref(false)
const notificationCount = ref(3)
const hasHealthAlert = ref(false)
const username = ref('Admin')

const sidebarWidth = computed(() => (isCollapsed.value ? '64px' : '200px'))

const activeMenu = computed(() => route.path)

const breadcrumbs = computed(() => {
  const path = route.path
  const titleMap: Record<string, string> = {
    '/dashboard': '工作台',
    '/projects': '项目',
    '/datasets': '数据集',
    '/datasets/upload': '数据集上传',
    '/training/plans': '训练计划',
    '/training/plans/create': '创建训练计划',
  }

  const items = []
  const segments = path.split('/').filter(Boolean)

  segments.forEach((segment, index) => {
    const itemPath = '/' + segments.slice(0, index + 1).join('/')
    const title = titleMap[itemPath] || segment
    items.push({ path: itemPath, title })
  })

  return items
})

const userInitial = computed(() => username.value.charAt(0).toUpperCase())

const healthIcon = computed(() => (hasHealthAlert.value ? WarningFilled : SuccessFilled))

const toggleCollapse = () => {
  isCollapsed.value = !isCollapsed.value
}
</script>

<style scoped>
.app-shell {
  height: 100vh;
  background: #0f1419;
}

.app-shell__aside {
  background: #0f1419;
  border-right: 1px solid #2c3e50;
  transition: width 0.3s ease;
  display: flex;
  flex-direction: column;
}

.app-shell__aside--collapsed {
  width: 64px !important;
}

.app-shell__logo {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px;
  border-bottom: 1px solid #2c3e50;
}

.app-shell__logo-text {
  font-size: 18px;
  font-weight: 600;
  color: #e4e7ed;
  background: linear-gradient(135deg, #00d4ff, #0099cc);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.app-shell__menu {
  border: none;
  flex: 1;
  padding: 16px 0;
}

.app-shell__menu .el-menu-item {
  margin: 4px 12px;
  border-radius: 6px;
  transition: all 0.3s ease;
}

.app-shell__menu .el-menu-item:hover {
  background: rgba(0, 212, 255, 0.1);
}

.app-shell__menu .el-menu-item.is-active {
  background: rgba(0, 212, 255, 0.15);
  border-left: 3px solid #00d4ff;
}

.app-shell__footer {
  padding: 20px;
  border-top: 1px solid #2c3e50;
  text-align: center;
}

.app-shell__collapse-btn {
  cursor: pointer;
  transition: all 0.3s ease;
}

.app-shell__collapse-btn:hover {
  color: #00d4ff;
}

.app-shell__main {
  background: #0f1419;
  display: flex;
  flex-direction: column;
}

.app-shell__header {
  background: #151c24;
  border-bottom: 1px solid #2c3e50;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
}

.app-shell__breadcrumb {
  flex: 1;
}

.app-shell__breadcrumb :deep(.el-breadcrumb__inner) {
  color: #a8abb2;
}

.app-shell__breadcrumb :deep(.el-breadcrumb__inner.is-link) {
  color: #a8abb2;
}

.app-shell__breadcrumb :deep(.el-breadcrumb__item:last-child .el-breadcrumb__inner) {
  color: #e4e7ed;
  font-weight: 500;
}

.app-shell__header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.app-shell__health,
.app-shell__notification {
  cursor: pointer;
  transition: all 0.3s ease;
}

.app-shell__health:hover,
.app-shell__notification:hover {
  color: #00d4ff;
}

.app-shell__user {
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 6px;
  transition: all 0.3s ease;
}

.app-shell__user:hover {
  background: rgba(0, 212, 255, 0.1);
}

.app-shell__username {
  font-size: 14px;
  color: #e4e7ed;
}

.app-shell__content {
  padding: 24px;
  overflow-y: auto;
}
</style>
