import { defineStore } from 'pinia'
import { ref } from 'vue'

interface LoadingState {
  loading: boolean
  loadingText: string
  loadingTitle: string
  loadingProgress: number
  loadingType: 'default' | 'success' | 'error' | 'warning'
}

export const useLoadingStore = defineStore('loading', () => {
  const loading = ref(false)
  const loadingText = ref('加载中...')
  const loadingTitle = ref('')
  const loadingProgress = ref(0)
  const loadingType = ref<'default' | 'success' | 'error' | 'warning'>('default')

  // 显示加载
  const showLoading = (text = '加载中...', title = '') => {
    loading.value = true
    loadingText.value = text
    loadingTitle.value = title
  }

  // 隐藏加载
  const hideLoading = () => {
    loading.value = false
    loadingText.value = '加载中...'
    loadingTitle.value = ''
    loadingProgress.value = 0
  }

  // 更新加载进度
  const updateProgress = (progress: number, type?: 'default' | 'success' | 'error' | 'warning') => {
    loadingProgress.value = Math.max(0, Math.min(100, progress))
    if (type) {
      loadingType.value = type
    }
  }

  // 设置加载文本
  const setLoadingText = (text: string) => {
    loadingText.value = text
  }

  // 设置加载标题
  const setLoadingTitle = (title: string) => {
    loadingTitle.value = title
  }

  // 设置加载类型
  const setLoadingType = (type: 'default' | 'success' | 'error' | 'warning') => {
    loadingType.value = type
  }

  // 带时间的加载
  const showTimedLoading = (text = '加载中...', duration = 3000, title = '') => {
    showLoading(text, title)
    
    setTimeout(() => {
      hideLoading()
    }, duration)
  }

  // 带进度的加载
  const showProgressLoading = (text = '加载中...', title = '') => {
    showLoading(text, title)
    loadingProgress.value = 0
    
    // 模拟进度更新
    const progressInterval = setInterval(() => {
      loadingProgress.value += 10
      if (loadingProgress.value >= 100) {
        clearInterval(progressInterval)
        setTimeout(hideLoading, 500)
      }
    }, 200)
  }

  // 错误加载
  const showErrorLoading = (text = '加载失败...', title = '错误') => {
    showLoading(text, title)
    setLoadingType('error')
    
    setTimeout(() => {
      hideLoading()
    }, 2000)
  }

  // 成功加载
  const showSuccessLoading = (text = '加载成功...', title = '成功') => {
    showLoading(text, title)
    setLoadingType('success')
    
    setTimeout(() => {
      hideLoading()
    }, 2000)
  }

  return {
    loading,
    loadingText,
    loadingTitle,
    loadingProgress,
    loadingType,
    showLoading,
    hideLoading,
    updateProgress,
    setLoadingText,
    setLoadingTitle,
    setLoadingType,
    showTimedLoading,
    showProgressLoading,
    showErrorLoading,
    showSuccessLoading
  }
})