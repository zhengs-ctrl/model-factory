import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

type RetryableRequestConfig = {
  _retry?: boolean
  url?: string
  headers?: Record<string, string>
  silentError?: boolean
}

// 创建axios实例
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.token) {
      config.headers.Authorization = `Bearer ${authStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response
  },
  async (error) => {
    const authStore = useAuthStore()
    
    if (error.response) {
      const { status, data } = error.response
      const originalRequest = (error.config || {}) as RetryableRequestConfig
      const isRefreshRequest = originalRequest.url?.includes('/auth/refresh')
      const silentError = originalRequest.silentError === true
      let errorHandled = false
      
      // 处理401未授权
      if (status === 401) {
        if (isRefreshRequest || originalRequest._retry || !authStore.token) {
          authStore.logout()
          if (window.location.pathname !== '/login') {
            window.location.href = '/login'
          }
          return Promise.reject(error)
        }

        // 尝试刷新token
        try {
          originalRequest._retry = true
          await authStore.refreshToken()
          // 重新发送原请求
          originalRequest.headers = originalRequest.headers || {}
          originalRequest.headers.Authorization = `Bearer ${authStore.token}`
          return apiClient(originalRequest)
        } catch (refreshError) {
          // 刷新token失败，登出用户
          authStore.logout()
          window.location.href = '/login'
          return Promise.reject(refreshError)
        }
      }
      
      // 处理403权限不足
      if (status === 403) {
        if (!silentError) ElMessage.error('权限不足，无法执行此操作')
        errorHandled = true
      }
      
      // 处理404未找到
      if (status === 404) {
        if (!silentError) ElMessage.error('请求的资源不存在')
        errorHandled = true
      }
      
      // 处理500服务器错误
      if (status === 500) {
        if (!silentError) ElMessage.error('服务器内部错误')
        errorHandled = true
      }
      
      // 处理表单验证错误
      if (status === 422) {
        if (!silentError) {
          if (Array.isArray(data?.detail) && data.detail.length > 0) {
            const firstDetail = data.detail[0] || {}
            const detailMessage = String(firstDetail.msg || '')
            const location = Array.isArray(firstDetail.loc) ? firstDetail.loc.map(String) : []
            const isPageSizeLimit = location.includes('page_size') && detailMessage.includes('less than or equal to')
            ElMessage.error(isPageSizeLimit ? '请求数量超过系统限制，请缩小分页数量后重试' : (detailMessage || '请求参数校验失败'))
          } else {
            ElMessage.error('请求参数校验失败')
          }
        }
        errorHandled = true
      }
      
      // 处理其他错误
      if (!errorHandled && data?.detail && !silentError) {
        ElMessage.error(data.detail)
      }
    } else if (error.request) {
      // 网络错误
      if (!(error.config as RetryableRequestConfig)?.silentError) {
        ElMessage.error('网络连接失败，请检查网络设置')
      }
    } else {
      // 请求配置错误
      if (!(error.config as RetryableRequestConfig)?.silentError) {
        ElMessage.error('请求配置错误')
      }
    }
    
    return Promise.reject(error)
  }
)

// API接口集合
export const api = {
  // 认证相关
  auth: {
    login: (data: { username: string; password: string }) => 
      apiClient.post('/auth/login', data),
    
    register: (data: any) => 
      apiClient.post('/auth/register', data),
    
    logout: () => 
      apiClient.post('/auth/logout'),
    
    refresh: () => 
      apiClient.post('/auth/refresh'),
    
    getCurrentUser: () => 
      apiClient.get('/auth/me'),
    
    updateProfile: (data: any) => 
      apiClient.put('/auth/profile', data),
    
    changePassword: (data: { old_password: string; new_password: string }) => 
      apiClient.put('/auth/password', data),
    
    forgotPassword: (data: { email: string }) => 
      apiClient.post('/auth/forgot-password', data),
    
    resetPassword: (data: { token: string; new_password: string }) => 
      apiClient.post('/auth/reset-password', data),
  },

  // 项目相关
  project: {
    getList: (params?: any) => 
      apiClient.get('/projects', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/projects/${id}`),

    getLeaderboard: (id: string | number) =>
      apiClient.get(`/projects/${id}/leaderboard`),

    getAutoTune: (id: string | number) =>
      apiClient.get(`/projects/${id}/auto-tune`),

    updateAutoTune: (id: string | number, data: any) =>
      apiClient.put(`/projects/${id}/auto-tune`, data),

    enableAutoTune: (id: string | number) =>
      apiClient.post(`/projects/${id}/auto-tune/enable`),

    disableAutoTune: (id: string | number) =>
      apiClient.post(`/projects/${id}/auto-tune/disable`),

    runNextAutoTune: (id: string | number) =>
      apiClient.post(`/projects/${id}/auto-tune/run-next`),

    getAutoTuneHistory: (id: string | number) =>
      apiClient.get(`/projects/${id}/auto-tune/history`),
    
    create: (data: any) => 
      apiClient.post('/projects', data),
    
    update: (id: string, data: any) => 
      apiClient.put(`/projects/${id}`, data),
    
    delete: (id: string) => 
      apiClient.delete(`/projects/${id}`),
    
    getStats: (id: string) => 
      apiClient.get(`/projects/${id}/stats`),
    
    getMembers: (id: string) => 
      apiClient.get(`/projects/${id}/members`),
    
    addMember: (id: string, data: any) => 
      apiClient.post(`/projects/${id}/members`, data),
    
    removeMember: (id: string, userId: string) => 
      apiClient.delete(`/projects/${id}/members/${userId}`),
    
    getDatasets: (id: string) => 
      apiClient.get(`/projects/${id}/datasets`),
    
    getModels: (id: string) => 
      apiClient.get(`/projects/${id}/models`),
  },

  // 数据集相关
  dataset: {
    getList: (params?: any) => 
      apiClient.get('/datasets', { params }),

    getProjectOverview: () =>
      apiClient.get('/datasets/project-overview'),

    getProjectDetail: (projectId: string | number) =>
      apiClient.get('/datasets/project-detail', { params: { project_id: projectId } }),
    
    getDetail: (id: string) => 
      apiClient.get(`/datasets/${id}`),
    
    create: (data: any) => 
      apiClient.post('/datasets', data),
    
    update: (id: string, data: any) => 
      apiClient.put(`/datasets/${id}`, data),
    
    delete: (id: string) => 
      apiClient.delete(`/datasets/${id}`),
    
    upload: (
      id: string,
      versionId: string | number,
      formData: FormData,
      onUploadProgress?: (percent: number, loaded: number, total: number) => void,
    ) => 
      apiClient.post(`/datasets/${id}/upload`, formData, {
        params: { version_id: versionId },
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 0,
        onUploadProgress: (progressEvent) => {
          const total = progressEvent.total ?? 0
          const loaded = progressEvent.loaded ?? 0
          const percent = total > 0 ? Math.min(100, Math.round((loaded / total) * 100)) : 0
          onUploadProgress?.(percent, loaded, total)
        },
      }),
    
    download: (id: string, format: string) => 
      apiClient.get(`/datasets/${id}/download/${format}`),
    
    getStatistics: (id: string) => 
      apiClient.get(`/datasets/${id}/statistics`),
    
    getQualityReports: (id: string) => 
      apiClient.get(`/datasets/${id}/quality-reports`),
    
    createVersion: (id: string, data: any) => 
      apiClient.post(`/datasets/${id}/versions`, data),

    getVersions: (id: string) =>
      apiClient.get(`/datasets/${id}/versions`),

    setCurrentVersion: (id: string | number, versionId: string | number) =>
      apiClient.put(`/datasets/${id}/versions/${versionId}/set-current`),

    deleteVersion: (id: string | number, versionId: string | number) =>
      apiClient.delete(`/datasets/${id}/versions/${versionId}`),

    getAnnotationSamples: (id: string | number, versionId: string | number, params?: any) =>
      apiClient.get(`/datasets/${id}/versions/${versionId}/annotation-samples`, { params }),

    getAnnotationImage: (id: string | number, versionId: string | number, imageId: string) =>
      apiClient.get(`/datasets/${id}/versions/${versionId}/annotation-image`, {
        params: { image_id: imageId },
        responseType: 'blob',
      }),

    triggerQc: (id: string, versionId: string | number) =>
      apiClient.post(`/datasets/${id}/trigger-qc`, null, { params: { version_id: versionId } }),

    getQcRecords: (id: string) =>
      apiClient.get(`/datasets/${id}/qc-records`),
  },

  // 基础模型相关
  baseModels: {
    getList: (params?: any) => 
      apiClient.get('/base-models', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/base-models/${id}`),
    
    create: (data: any) => 
      apiClient.post('/base-models', data),
    
    update: (id: string, data: any) => 
      apiClient.put(`/base-models/${id}`, data),
    
    delete: (id: string) => 
      apiClient.delete(`/base-models/${id}`),
    
    download: (id: string, format: string) => 
      apiClient.get(`/base-models/${id}/download/${format}`),
  },

  // 训练计划相关
  training_tasks: {
    getList: (params?: any) =>
      apiClient.get('/training-tasks', { params }),

    getProjectOverview: () =>
      apiClient.get('/training-tasks/project-overview'),

    getProjectDetail: (projectId: string | number) =>
      apiClient.get('/training-tasks/project-detail', { params: { project_id: projectId } }),

    getDetail: (id: string | number) =>
      apiClient.get(`/training-tasks/${id}`),

    create: (data: any) =>
      apiClient.post('/training-tasks', data),

    update: (id: string | number, data: any) =>
      apiClient.put(`/training-tasks/${id}`, data),

    getLeaderboard: (id: string | number) =>
      apiClient.get(`/training-tasks/${id}/leaderboard`),

    getAutoTune: (id: string | number) =>
      apiClient.get(`/training-tasks/${id}/auto-tune`),

    updateAutoTune: (id: string | number, data: any) =>
      apiClient.put(`/training-tasks/${id}/auto-tune`, data),

    enableAutoTune: (id: string | number, channel?: string) =>
      apiClient.post(`/training-tasks/${id}/auto-tune/enable`, null, { params: channel ? { channel } : undefined }),

    disableAutoTune: (id: string | number, channel?: string) =>
      apiClient.post(`/training-tasks/${id}/auto-tune/disable`, null, { params: channel ? { channel } : undefined }),

    runNextAutoTune: (id: string | number, channel?: string) =>
      apiClient.post(`/training-tasks/${id}/auto-tune/run-next`, null, { params: channel ? { channel } : undefined }),

    getAutoTuneHistory: (id: string | number, channel?: string) =>
      apiClient.get(`/training-tasks/${id}/auto-tune/history`, { params: channel ? { channel } : undefined }),
  },

  // 训练计划相关
  training_plans: {
    getList: (params?: any) => 
      apiClient.get('/training-plans', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/training-plans/${id}`),

    update: (id: string, data: any) =>
      apiClient.put(`/training-plans/${id}`, data),
    
    create: (data: any) => 
      apiClient.post('/training-plans', data),

    delete: (id: string | number) =>
      apiClient.delete(`/training-plans/${id}`),

    cloneStart: (id: string | number, sourceTrialId?: string | number) =>
      apiClient.post(`/training-plans/${id}/clone-start`, null, {
        params: sourceTrialId ? { source_trial_id: sourceTrialId } : undefined,
      }),

    getLeaderboard: (id: string | number) =>
      apiClient.get(`/training-plans/${id}/leaderboard`),

    getAnalysisHistory: (id: string | number) =>
      apiClient.get(`/training-plans/${id}/analysis-history`),
    
    start: (id: string, options?: any) => 
      apiClient.post(`/training-plans/${id}/start`, options),
    
    stop: (id: string) => 
      apiClient.post(`/training-plans/${id}/stop`),
    
  },

  // 试验相关
  trials: {
    getList: (params?: any) => 
      apiClient.get('/trials', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/trials/${id}`),
    
    getLogs: (id: string, params?: any) => 
      apiClient.get(`/trials/${id}/logs`, { params }),
    
    cancel: (id: string) => 
      apiClient.post(`/trials/${id}/cancel`),

    delete: (id: string | number) =>
      apiClient.delete(`/trials/${id}`),
    
    getMetrics: (id: string, params?: any) => 
      apiClient.get(`/trials/${id}/metrics`, { params }),

    getAnalysis: (id: string | number) =>
      apiClient.get(`/trials/${id}/analysis`),

    createAnalysis: (id: string | number) =>
      apiClient.post(`/trials/${id}/analysis`),

    getHybridOptimizationPreview: (id: string | number) =>
      apiClient.get(`/trials/${id}/hybrid-optimization-preview`),

    startHybridOptimization: (id: string | number) =>
      apiClient.post(`/trials/${id}/start-hybrid-optimization`),
    
  },

  experimentComparison: {
    getTaskTrials: (params: { task_id: number; status?: string }) =>
      apiClient.get('/experiment-comparison/task-trials', { params }),

    compareTaskTrials: (data: { trial_ids: number[] }) =>
      apiClient.post('/experiment-comparison/task-trials/compare', data),

    getProjectTasks: (params: { project_id: number; selection_mode?: 'best_trial' | 'latest_completed' }) =>
      apiClient.get('/experiment-comparison/project-tasks', { params }),

    compareProjectTasks: (data: { task_ids: number[]; selection_mode?: 'best_trial' | 'latest_completed' }) =>
      apiClient.post('/experiment-comparison/project-tasks/compare', data),
  },

  modelTesting: {
    getTasks: (params?: any) =>
      apiClient.get('/model-tests', { params }),

    createTask: (data: any) =>
      apiClient.post('/model-tests', data),

    getTask: (id: string | number) =>
      apiClient.get(`/model-tests/${id}`),

    getResults: (id: string | number) =>
      apiClient.get(`/model-tests/${id}/results`),

    singleImage: (formData: FormData) =>
      apiClient.post('/model-tests/single-image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 0,
      }),
  },

  // 模型相关
  models: {
    getArtifacts: (params?: any) =>
      apiClient.get('/models/artifacts', { params }),

    getArtifact: (id: string | number) =>
      apiClient.get(`/models/artifacts/${id}`),

    getRegistrations: (params?: any) =>
      apiClient.get('/models/registrations', { params }),

    register: (data: any) =>
      apiClient.post('/models/registrations', data),

    getRegistration: (id: string | number) =>
      apiClient.get(`/models/registrations/${id}`),

    getScores: (params?: any) =>
      apiClient.get('/models/scores', { params }),

    getScoreDetail: (id: string | number) =>
      apiClient.get(`/models/scores/${id}`),

    getLatestScore: (id: string | number) =>
      apiClient.get(`/models/registrations/${id}/score`),

    createScore: (id: string | number) =>
      apiClient.post(`/models/registrations/${id}/score`),

    updateStatus: (id: string | number, data: any) =>
      apiClient.put(`/models/registrations/${id}/status`, data),
  },

  // 报告相关
  reports: {
    getList: (params?: any) => 
      apiClient.get('/reports', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/reports/${id}`),

    getHtml: (id: string | number) =>
      apiClient.get(`/reports/${id}/html`, {
        responseType: 'text',
        transformResponse: [(data) => data],
      }),
    
    create: (data: any) => 
      apiClient.post('/reports', data),
    
  },

  // 发布相关
  releases: {
    getList: (params?: any) => 
      apiClient.get('/releases', { params }),
    
    getDetail: (id: string) => 
      apiClient.get(`/releases/${id}`),
    
    create: (data: any) => 
      apiClient.post('/releases', data),
    
    approve: (id: string, data: any) => 
      apiClient.post(`/releases/${id}/approve`, null, { params: data }),
    
    reject: (id: string, data: any) => 
      apiClient.post(`/releases/${id}/reject`, null, { params: data }),
  },

  system: {
    getSummary: () =>
      apiClient.get('/system/summary'),

    getWorkspaceOverview: () =>
      apiClient.get('/system/workspace-overview'),

    getLlmUsage: (config?: any) =>
      apiClient.get('/system/llm-usage', config),

    getLlmConfig: (config?: any) =>
      apiClient.get('/system/llm-config', config),

    updateLlmConfig: (data: any, config?: any) =>
      apiClient.put('/system/llm-config', data, config),

    testLlmConfig: () =>
      apiClient.post('/system/llm-config/test'),

    getGpus: () =>
      apiClient.get('/system/gpus'),

    getMonitoringSnapshot: () =>
      apiClient.get('/system/monitoring/snapshot'),
  },
}

export default apiClient
