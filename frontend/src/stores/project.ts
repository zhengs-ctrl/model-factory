import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'

interface Project {
  id: string
  name: string
  description: string
  status: 'active' | 'inactive' | 'archived'
  created_by: string
  created_at: string
  updated_at: string
  member_count: number
  dataset_count: number
  model_count: number
}

interface ProjectState {
  projects: Project[]
  currentProject: Project | null
  isLoading: boolean
  totalCount: number
  currentPage: number
  pageSize: number
}

export const useProjectStore = defineStore('project', () => {
  const projects = ref<Project[]>([])
  const currentProject = ref<Project | null>(null)
  const isLoading = ref(false)
  const totalCount = ref(0)
  const currentPage = ref(1)
  const pageSize = ref(10)

  // 获取项目列表
  const fetchProjects = async (params?: any) => {
    isLoading.value = true
    try {
      const response = await api.project.getList(params)
      projects.value = response.data.items
      totalCount.value = response.data.total
      currentPage.value = params?.page || 1
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 获取项目详情
  const fetchProjectDetail = async (projectId: string) => {
    isLoading.value = true
    try {
      const response = await api.project.getDetail(projectId)
      currentProject.value = response.data
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 创建项目
  const createProject = async (projectData: any) => {
    isLoading.value = true
    try {
      const response = await api.project.create(projectData)
      projects.value.unshift(response.data)
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 更新项目
  const updateProject = async (projectId: string, projectData: any) => {
    isLoading.value = true
    try {
      const response = await api.project.update(projectId, projectData)
      const index = projects.value.findIndex(p => p.id === projectId)
      if (index !== -1) {
        projects.value[index] = response.data
      }
      if (currentProject.value?.id === projectId) {
        currentProject.value = response.data
      }
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 删除项目
  const deleteProject = async (projectId: string) => {
    isLoading.value = true
    try {
      await api.project.delete(projectId)
      projects.value = projects.value.filter(p => p.id !== projectId)
      if (currentProject.value?.id === projectId) {
        currentProject.value = null
      }
      return true
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 项目成员管理
  const addMember = async (projectId: string, memberData: any) => {
    try {
      const response = await api.project.addMember(projectId, memberData)
      if (currentProject.value) {
        currentProject.value.member_count += 1
      }
      return response.data
    } catch (error) {
      throw error
    }
  }

  const removeMember = async (projectId: string, userId: string) => {
    try {
      await api.project.removeMember(projectId, userId)
      if (currentProject.value) {
        currentProject.value.member_count -= 1
      }
      return true
    } catch (error) {
      throw error
    }
  }

  // 获取项目统计信息
  const fetchProjectStats = async (projectId: string) => {
    try {
      const response = await api.project.getStats(projectId)
      return response.data
    } catch (error) {
      throw error
    }
  }

  const paginatedProjects = computed(() => {
    const start = (currentPage.value - 1) * pageSize.value
    const end = start + pageSize.value
    return projects.value.slice(start, end)
  })

  return {
    projects,
    currentProject,
    isLoading,
    totalCount,
    currentPage,
    pageSize,
    paginatedProjects,
    fetchProjects,
    fetchProjectDetail,
    createProject,
    updateProject,
    deleteProject,
    addMember,
    removeMember,
    fetchProjectStats
  }
})