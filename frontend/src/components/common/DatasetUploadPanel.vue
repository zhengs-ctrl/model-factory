<template>
  <div v-if="store.hasTask">
    <el-dialog
      :model-value="store.visible"
      title="数据集上传任务"
      width="560px"
      :close-on-click-modal="false"
      @update:model-value="handleDialogVisibility"
    >
      <template v-if="store.activeDataset && store.activeVersion">
        <p>数据集：{{ store.activeDataset.name }}</p>
        <p>版本：{{ store.activeVersion.version }}</p>
        <input
          v-if="!store.submitting && !store.selectedFile"
          type="file"
          accept=".zip,.tar,.gz,.tgz,.tar.gz"
          @change="handleFileChange"
        />
        <div v-if="store.selectedFile" class="upload-meta">
          <span>文件：{{ store.selectedFile.name }}</span>
          <span>大小：{{ store.formatFileSize(store.selectedFile.size) }}</span>
        </div>
        <div v-if="store.selectedFile" class="upload-progress">
          <div class="upload-progress__header">
            <span>{{ store.uploadProgressLabel }}</span>
            <span>{{ store.uploadProgress }}%</span>
          </div>
          <el-progress :percentage="store.uploadProgress" :status="store.uploadProgressStatus" />
        </div>
        <div
          v-if="store.selectedFile && (store.uploadProgress >= 100 || store.backendProgress > 0)"
          class="upload-progress backend-progress"
        >
          <div class="upload-progress__header">
            <span>服务端处理：{{ store.statusText }}</span>
            <span>{{ store.backendProgress }}%</span>
          </div>
          <el-progress :percentage="store.backendProgress" :status="store.backendProgressStatus" />
        </div>
        <p v-if="store.lastError" class="upload-error">{{ store.lastError }}</p>
      </template>
      <template #footer>
        <el-button @click="store.closePanel">收起</el-button>
        <el-button
          v-if="store.selectedFile && !store.submitting && !store.isTerminalState"
          type="primary"
          @click="store.startUpload"
        >
          上传
        </el-button>
        <el-button v-if="store.isTerminalState && !store.submitting" @click="handleDone">
          关闭任务
        </el-button>
      </template>
    </el-dialog>

    <button
      v-if="store.isBackgroundVisible"
      class="upload-fab"
      type="button"
      @click="store.openPanel"
    >
      <span class="upload-fab__title">上传任务</span>
      <span class="upload-fab__status">{{ store.statusText }}</span>
      <span class="upload-fab__progress">{{ Math.max(store.uploadProgress, store.backendProgress) }}%</span>
    </button>
  </div>
</template>

<script setup lang="ts">
import { useDatasetUploadStore } from '@/stores/datasetUpload'

const store = useDatasetUploadStore()

const handleFileChange = (event: Event) => {
  const target = event.target as HTMLInputElement
  store.setSelectedFile(target.files?.[0] || null)
}

const handleDialogVisibility = (value: boolean) => {
  if (value) {
    store.openPanel()
    return
  }
  store.closePanel()
}

const handleDone = () => {
  store.closePanel()
  store.resetTask()
}
</script>

<style scoped>
.upload-meta {
  margin-top: 12px;
  display: flex;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: #909399;
}

.upload-progress {
  margin-top: 16px;
}

.upload-progress__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 13px;
  color: #cfd3dc;
}

.upload-error {
  margin-top: 12px;
  color: #f56c6c;
  font-size: 13px;
}

.upload-fab {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 2100;
  display: grid;
  gap: 4px;
  min-width: 168px;
  padding: 14px 16px;
  border: 1px solid rgba(0, 212, 255, 0.2);
  border-radius: 16px;
  background: rgba(17, 24, 39, 0.94);
  color: #e5f7ff;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.35);
  cursor: pointer;
}

.upload-fab__title {
  font-size: 14px;
  font-weight: 600;
}

.upload-fab__status,
.upload-fab__progress {
  font-size: 12px;
  color: #9adfff;
}
</style>
