<template>
  <div id="app" class="app-container">
    <el-config-provider :locale="zhCn">
      <template v-if="isAuthenticated">
        <div class="app-shell">
          <AppSidebar />
          <div class="app-main">
            <AppHeader />
            <main class="content-area">
              <router-view />
            </main>
          </div>
        </div>
      </template>
      <main v-else class="auth-layout">
        <router-view />
      </main>
      <GlobalLoading />
      <GlobalMessage />
      <GlobalConfirm />
      <DatasetUploadPanel />
    </el-config-provider>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import GlobalLoading from '@/components/common/GlobalLoading.vue'
import GlobalMessage from '@/components/common/GlobalMessage.vue'
import GlobalConfirm from '@/components/common/GlobalConfirm.vue'
import DatasetUploadPanel from '@/components/common/DatasetUploadPanel.vue'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'

const authStore = useAuthStore()
const isAuthenticated = computed(() => authStore.isAuthenticated)

onMounted(async () => {
  authStore.initializeAuth()
  if (!authStore.isAuthenticated) return
  try {
    await authStore.getCurrentUser()
  } catch {
    authStore.logout()
  }
})
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  color: var(--mf-text-primary);
}

.app-shell {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  min-height: 100vh;
}

.app-main {
  min-width: 0;
  padding: 22px 22px 26px 0;
}

.content-area {
  min-height: calc(100vh - 92px);
  padding: 18px 0 0;
}

.auth-layout {
  min-height: 100vh;
  background:
    radial-gradient(circle at top left, rgba(44, 114, 255, 0.14), transparent 30%),
    radial-gradient(circle at bottom right, rgba(20, 184, 166, 0.12), transparent 28%),
    linear-gradient(180deg, #f9fbff 0%, #f3f6fb 100%);
}

@media (max-width: 1024px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .app-main {
    padding: 16px;
  }

  .content-area {
    padding-top: 14px;
  }
}
</style>
