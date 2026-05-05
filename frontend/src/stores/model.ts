import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'

interface Model {
  id: string
  name: string
  version: string
  description: string
  model_type: 'yolov5' | 'yolov8' | 'yolov10'
  base_model_id: string
  trial_id: string
  status: 'draft' | 'pending' | 'active' | 'archived' | 'deprecated'
  performance: {
    mAP: number
    fps: number
    parameters: number
    model_size: number
    inference_time: number
    memory_usage: number
  }
  metadata: Record<string, any>
  tags: string[]
  registered_by: string
  registered_at: string
  updated_at: string
  usage_count: number
}

interface ModelArtifact {
  id: string
  model_id: string
  format: 'pytorch' | 'onnx' | 'tensorflow' | 'tensorrt' | 'coreml' | 'tflite'
  file_path: string
  file_size: number
  download_url: string
  created_at: string
}

interface ModelRegistration {
  id: string
  model_id: string
  version: string
  name: string
  description: string
  tags: string[]
  review_status: 'pending' | 'approved' | 'rejected' | 'returned'
  review_comments: string
  reviewed_by: string
  reviewed_at: string
  release_notes: string
}

interface ModelState {
  models: Model[]
  currentModel: Model | null
  artifacts: ModelArtifact[]
  registrations: ModelRegistration[]
  releases: any[]
  isLoading: boolean
  totalCount: number
  currentPage: number
  pageSize: number
}

export const useModelStore = defineStore('model', () => {
  const models = ref<Model[]>([])
  const currentModel = ref<Model | null>(null)
  const artifacts = ref<ModelArtifact[]>([])
  const registrations = ref<ModelRegistration[]>([])
  const releases = ref<any[]>([])
  const isLoading = ref(false)
  const totalCount = ref(0)
  const currentPage = ref(1)
  const pageSize = ref(10)

  // 获取模型列表
  const fetchModels = async (params?: any) => {
    isLoading.value = true
    try {
      const response = await api.models.getList(params)
      models.value = response.data.items
      totalCount.value = response.data.total
      currentPage.value = params?.page || 1
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取模型详情
  const fetchModelDetail = async (modelId: string) => {
    isLoading.value = true
    try {
      const response = await api.models.getDetail(modelId)
      currentModel.value = response.data
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 创建模型
  const createModel = async (modelData: any) => {
    isLoading.value = true
    try {
      const response = await api.models.create(modelData)
      models.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 更新模型
  const updateModel = async (modelId: string, modelData: any) => {
    isLoading.value = true
    try {
      const response = await api.models.update(modelId, modelData)
      const index = models.value.findIndex(m => m.id === modelId)
      if (index !== -1) {
        models.value[index] = response.data
      }
      if (currentModel.value?.id === modelId) {
        currentModel.value = response.data
      }
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 删除模型
  const deleteModel = async (modelId: string) => {
    isLoading.value = true
    try {
      await api.models.delete(modelId)
      models.value = models.value.filter(m => m.id !== modelId)
      if (currentModel.value?.id === modelId) {
        currentModel.value = null
      }
      return true
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 注册模型
  const registerModel = async (registrationData: any) => {
    isLoading.value = true
    try {
      const response = await api.models.register(registrationData)
      registrations.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取模型注册列表
  const fetchRegistrations = async (params?: any) => {
    isLoading.value = true
    try {
      const response = await api.models.getRegistrations(params)
      registrations.value = response.data.items
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 审批模型注册
  const reviewRegistration = async (registrationId: string, reviewData: any) => {
    try {
      const response = await api.models.reviewRegistration(registrationId, reviewData)
      const index = registrations.value.findIndex(r => r.id === registrationId)
      if (index !== -1) {
        registrations.value[index] = response.data
      }
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取模型制品
  const fetchModelArtifacts = async (modelId: string) => {
    isLoading.value = true
    try {
      const response = await api.models.getArtifacts(modelId)
      artifacts.value = response.data
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 导出模型
  const exportModel = async (modelId: string, format: string, options?: any) => {
    try {
      const response = await api.models.export(modelId, format, options)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取模型性能指标
  const fetchModelPerformance = async (modelId: string) => {
    try {
      const response = await api.models.getPerformance(modelId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 模型版本管理
  const createVersion = async (modelId: string, versionData: any) => {
    try {
      const response = await api.models.createVersion(modelId, versionData)
      models.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取模型发布历史
  const fetchReleaseHistory = async (modelId: string) => {
    try {
      const response = await api.models.getReleaseHistory(modelId)
      releases.value = response.data
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 发布模型
  const releaseModel = async (modelId: string, releaseData: any) => {
    try {
      const response = await api.models.release(modelId, releaseData)
      releases.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 模型标签管理
  const addModelTag = async (modelId: string, tag: string) => {
    try {
      const response = await api.models.addTag(modelId, tag)
      if (currentModel.value) {
        if (!currentModel.value.tags.includes(tag)) {
          currentModel.value.tags.push(tag)
        }
      }
      return response.data
    } catch (error) {
      throw error
    }
  }

  const removeModelTag = async (modelId: string, tag: string) => {
    try {
      await api.models.removeTag(modelId, tag)
      if (currentModel.value) {
        currentModel.value.tags = currentModel.value.tags.filter(t => t !== tag)
      }
      return true
    } catch (error) {
      throw error
    }
  }

  // 获取模型使用统计
  const getModelStats = async (modelId: string) => {
    try {
      const response = await api.models.getStats(modelId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取模型排行榜
  const getModelRanking = async (params?: any) => {
    try {
      const response = await api.models.getRanking(params)
      return response.data
    } catch (error) {
      throw error
    }
  }

  const paginatedModels = computed(() => {
    const start = (currentPage.value - 1) * pageSize.value
    const end = start + pageSize.value
    return models.value.slice(start, end)
  })

  return {
    models,
    currentModel,
    artifacts,
    registrations,
    releases,
    isLoading,
    totalCount,
    currentPage,
    pageSize,
    paginatedModels,
    fetchModels,
    fetchModelDetail,
    createModel,
    updateModel,
    deleteModel,
    registerModel,
    fetchRegistrations,
    reviewRegistration,
    fetchModelArtifacts,
    exportModel,
    fetchModelPerformance,
    createVersion,
    fetchReleaseHistory,
    releaseModel,
    addModelTag,
    removeModelTag,
    getModelStats,
    getModelRanking
  }
})