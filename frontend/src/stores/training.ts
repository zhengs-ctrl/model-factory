import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'

interface TrainingPlan {
  id: string
  name: string
  description: string
  base_model_id: string
  dataset_id: string
  model_type: 'yolov5' | 'yolov8' | 'yolov10'
  epochs: number
  batch_size: number
  learning_rate: float
  optimizer: string
  loss_function: string
  augmentations: string[]
  hyperparameters: Record<string, any>
  status: 'draft' | 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  created_by: string
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
}

interface Trial {
  id: string
  training_plan_id: string
  name: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number
  current_epoch: number
  total_epochs: number
  loss: number
  accuracy: float
  mAP: float
  started_at: string
  completed_at?: string
  logs: string[]
  metrics: Record<string, any>
}

interface TrainingState {
  plans: TrainingPlan[]
  trials: Trial[]
  currentPlan: TrainingPlan | null
  currentTrial: Trial | null
  isLoading: boolean
  totalCount: number
  currentPage: number
  pageSize: number
}

export const useTrainingStore = defineStore('training', () => {
  const plans = ref<TrainingPlan[]>([])
  const trials = ref<Trial[]>([])
  const currentPlan = ref<TrainingPlan | null>(null)
  const currentTrial = ref<Trial | null>(null)
  const isLoading = ref(false)
  const totalCount = ref(0)
  const currentPage = ref(1)
  const pageSize = ref(10)

  // 获取训练计划列表
  const fetchPlans = async (params?: any) => {
    isLoading.value = true
    try {
      const response = await api.training_plans.getList(params)
      plans.value = response.data.items
      totalCount.value = response.data.total
      currentPage.value = params?.page || 1
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取训练计划详情
  const fetchPlanDetail = async (planId: string) => {
    isLoading.value = true
    try {
      const response = await api.training_plans.getDetail(planId)
      currentPlan.value = response.data
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 创建训练计划
  const createPlan = async (planData: any) => {
    isLoading.value = true
    try {
      const response = await api.training_plans.create(planData)
      plans.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 更新训练计划
  const updatePlan = async (planId: string, planData: any) => {
    isLoading.value = true
    try {
      const response = await api.training_plans.update(planId, planData)
      const index = plans.value.findIndex(p => p.id === planId)
      if (index !== -1) {
        plans.value[index] = response.data
      }
      if (currentPlan.value?.id === planId) {
        currentPlan.value = response.data
      }
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 删除训练计划
  const deletePlan = async (planId: string) => {
    isLoading.value = true
    try {
      await api.training_plans.delete(planId)
      plans.value = plans.value.filter(p => p.id !== planId)
      if (currentPlan.value?.id === planId) {
        currentPlan.value = null
      }
      return true
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 启动训练计划
  const startTraining = async (planId: string, options?: any) => {
    try {
      const response = await api.training_plans.start(planId, options)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 停止训练计划
  const stopTraining = async (trialId: string) => {
    try {
      const response = await api.trials.stop(trialId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取试验列表
  const fetchTrials = async (params?: any) => {
    isLoading.value = true
    try {
      const response = await api.trials.getList(params)
      trials.value = response.data.items
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取试验详情
  const fetchTrialDetail = async (trialId: string) => {
    isLoading.value = true
    try {
      const response = await api.trials.getDetail(trialId)
      currentTrial.value = response.data
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取试验日志
  const fetchTrialLogs = async (trialId: string, params?: any) => {
    try {
      const response = await api.trials.getLogs(trialId, params)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取训练状态
  const getTrainingStatus = async (trialId: string) => {
    try {
      const response = await api.trials.getStatus(trialId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 重新启动失败的试验
  const restartTrial = async (trialId: string, options?: any) => {
    try {
      const response = await api.trials.restart(trialId, options)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 取消试验
  const cancelTrial = async (trialId: string) => {
    try {
      const response = await api.trials.cancel(trialId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 获取训练统计信息
  const getTrainingStats = async () => {
    try {
      const response = await api.training_plans.getStats()
      return response.data
    } catch (error) {
      throw error
    }
  }

  const paginatedPlans = computed(() => {
    const start = (currentPage.value - 1) * pageSize.value
    const end = start + pageSize.value
    return plans.value.slice(start, end)
  })

  return {
    plans,
    trials,
    currentPlan,
    currentTrial,
    isLoading,
    totalCount,
    currentPage,
    pageSize,
    paginatedPlans,
    fetchPlans,
    fetchPlanDetail,
    createPlan,
    updatePlan,
    deletePlan,
    startTraining,
    stopTraining,
    fetchTrials,
    fetchTrialDetail,
    fetchTrialLogs,
    getTrainingStatus,
    restartTrial,
    cancelTrial,
    getTrainingStats
  }
})