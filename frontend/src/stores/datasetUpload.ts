import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'
import { api } from '@/api'

interface DatasetRef {
  id: number
  name: string
}

interface VersionRef {
  id: number
  version: string
  status: string
}

const VERSION_PROGRESS_MAP: Record<string, number> = {
  uploading: 10,
  extracting: 45,
  validating: 70,
  syncing: 90,
  uploaded: 100,
  valid: 100,
  failed: 100,
}

const VERSION_STATUS_MAP: Record<string, string> = {
  active: '可用',
  uploading: '接收上传',
  extracting: '解压中',
  validating: '校验中',
  syncing: '同步到对象存储',
  uploaded: '已上传',
  valid: '质检完成',
  failed: '处理失败',
}

export const useDatasetUploadStore = defineStore('dataset-upload', () => {
  const visible = ref(false)
  const activeDataset = ref<DatasetRef | null>(null)
  const activeVersion = ref<VersionRef | null>(null)
  const selectedFile = ref<File | null>(null)
  const uploadProgress = ref(0)
  const backendProgress = ref(0)
  const submitting = ref(false)
  const lastError = ref('')

  let versionPollingTimer: number | null = null
  let versionPollingBusy = false

  const hasTask = computed(() => !!activeDataset.value && !!activeVersion.value)
  const isBackgroundVisible = computed(() => hasTask.value && !visible.value)
  const isTerminalState = computed(() => ['uploaded', 'failed', 'valid'].includes(activeVersion.value?.status || ''))

  const uploadProgressLabel = computed(() => {
    if (!selectedFile.value) return ''
    if (submitting.value && uploadProgress.value < 100) return '上传中'
    if (submitting.value && uploadProgress.value >= 100) return '上传完成，等待服务端处理'
    if (uploadProgress.value >= 100) return '上传完成'
    return '等待上传'
  })

  const uploadProgressStatus = computed(() => {
    if (!selectedFile.value) return undefined
    return uploadProgress.value >= 100 ? 'success' : undefined
  })

  const backendProgressStatus = computed(() => {
    if (!activeVersion.value) return undefined
    if (activeVersion.value.status === 'failed') return 'exception'
    return backendProgress.value >= 100 ? 'success' : undefined
  })

  const statusText = computed(() => {
    if (!activeVersion.value?.status) return '-'
    return VERSION_STATUS_MAP[activeVersion.value.status] || activeVersion.value.status
  })

  const resetTask = () => {
    stopVersionPolling()
    activeDataset.value = null
    activeVersion.value = null
    selectedFile.value = null
    uploadProgress.value = 0
    backendProgress.value = 0
    submitting.value = false
    lastError.value = ''
  }

  const closePanel = () => {
    visible.value = false
  }

  const openPanel = () => {
    if (!hasTask.value) return
    visible.value = true
  }

  const setTask = (dataset: DatasetRef, version: VersionRef) => {
    if (submitting.value && activeVersion.value?.id !== version.id) {
      ElMessage.warning('当前已有上传任务在进行，请等待完成后再发起新的上传')
      return false
    }
    activeDataset.value = dataset
    activeVersion.value = version
    backendProgress.value = VERSION_PROGRESS_MAP[version.status] ?? 0
    lastError.value = ''
    visible.value = true
    return true
  }

  const setSelectedFile = (file: File | null) => {
    selectedFile.value = file
    uploadProgress.value = file ? 0 : uploadProgress.value
    if (file) {
      lastError.value = ''
    }
  }

  const syncVersionState = (version: VersionRef | null) => {
    if (!version) return
    activeVersion.value = version
    backendProgress.value = VERSION_PROGRESS_MAP[version.status] ?? 0
  }

  const stopVersionPolling = () => {
    if (versionPollingTimer !== null) {
      window.clearInterval(versionPollingTimer)
      versionPollingTimer = null
    }
    versionPollingBusy = false
  }

  const fetchActiveVersion = async () => {
    if (!activeDataset.value || !activeVersion.value || versionPollingBusy) return
    versionPollingBusy = true
    try {
      const versionsRes = await api.dataset.getVersions(String(activeDataset.value.id))
      const matched = versionsRes.data.find((item: VersionRef) => item.id === activeVersion.value?.id) || versionsRes.data[0] || null
      syncVersionState(matched)
      if (matched && ['uploaded', 'failed', 'valid'].includes(matched.status)) {
        stopVersionPolling()
      }
    } finally {
      versionPollingBusy = false
    }
  }

  const startVersionPolling = () => {
    if (versionPollingTimer !== null) return
    void fetchActiveVersion()
    versionPollingTimer = window.setInterval(() => {
      void fetchActiveVersion()
    }, 1200)
  }

  const startUpload = async () => {
    if (!activeDataset.value || !activeVersion.value || !selectedFile.value) return false

    submitting.value = true
    uploadProgress.value = 0
    backendProgress.value = VERSION_PROGRESS_MAP[activeVersion.value.status] ?? 0
    lastError.value = ''

    try {
      const formData = new FormData()
      formData.append('file', selectedFile.value)
      await api.dataset.upload(
        String(activeDataset.value.id),
        activeVersion.value.id,
        formData,
        (percent) => {
          uploadProgress.value = percent
          if (percent >= 100) {
            startVersionPolling()
          }
        },
      )
      uploadProgress.value = 100
      await fetchActiveVersion()
      visible.value = false
      ElMessage.success('数据集上传完成')
      return true
    } catch (error: any) {
      await fetchActiveVersion()
      lastError.value = error?.response?.data?.detail || error?.message || '上传失败'
      ElMessage.error(lastError.value)
      return false
    } finally {
      submitting.value = false
    }
  }

  const formatFileSize = (size: number) => {
    if (size < 1024) return `${size} B`
    if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
    if (size < 1024 * 1024 * 1024) return `${(size / 1024 / 1024).toFixed(1)} MB`
    return `${(size / 1024 / 1024 / 1024).toFixed(1)} GB`
  }

  return {
    visible,
    activeDataset,
    activeVersion,
    selectedFile,
    uploadProgress,
    backendProgress,
    submitting,
    lastError,
    hasTask,
    isBackgroundVisible,
    isTerminalState,
    uploadProgressLabel,
    uploadProgressStatus,
    backendProgressStatus,
    statusText,
    formatFileSize,
    setTask,
    setSelectedFile,
    startUpload,
    closePanel,
    openPanel,
    fetchActiveVersion,
    resetTask,
  }
})
