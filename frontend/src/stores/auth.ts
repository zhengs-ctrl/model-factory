import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '@/api'

interface User {
  id: string
  username: string
  email: string
  role: string
  department?: string
  createdAt: string
  updatedAt: string
}

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const token = ref<string | null>(null)
  const isLoading = ref(false)

  const isAuthenticated = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

  // 初始化认证状态
  const initializeAuth = () => {
    const storedToken = localStorage.getItem('auth_token')
    const storedUser = localStorage.getItem('currentUser')
    
    if (storedToken && storedUser) {
      token.value = storedToken
      user.value = JSON.parse(storedUser)
    }
  }

  // 登录
  const login = async (username: string, password: string) => {
    isLoading.value = true
    try {
      const response = await api.auth.login({ username, password })
      const { access_token, user: userData } = response.data
      
      token.value = access_token
      user.value = userData
      
      // 保存到本地存储
      localStorage.setItem('auth_token', access_token)
      localStorage.setItem('currentUser', JSON.stringify(userData))
      
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 注册
  const register = async (userData: any) => {
    isLoading.value = true
    try {
      const response = await api.auth.register(userData)
      return response.data
    } catch (error) {
      throw error
    } finally {
      isLoading.value = false
    }
  }

  // 登出
  const logout = () => {
    token.value = null
    user.value = null
    localStorage.removeItem('auth_token')
    localStorage.removeItem('currentUser')
  }

  const getCurrentUser = async () => {
    const response = await api.auth.getCurrentUser()
    user.value = response.data
    localStorage.setItem('currentUser', JSON.stringify(response.data))
    return response.data
  }

  // 更新用户信息
  const updateProfile = async (profileData: any) => {
    try {
      const response = await api.auth.updateProfile(profileData)
      user.value = { ...user.value, ...response.data }
      localStorage.setItem('currentUser', JSON.stringify(user.value))
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 修改密码
  const changePassword = async (passwordData: any) => {
    try {
      const response = await api.auth.changePassword(passwordData)
      return response.data
    } catch (error) {
      throw error
    }
  }

  // 刷新令牌
  const refreshToken = async () => {
    try {
      const response = await api.auth.refresh()
      token.value = response.data.access_token
      localStorage.setItem('auth_token', token.value)
      return response.data
    } catch (error) {
      throw error
    }
  }

  return {
    user,
    token,
    isAuthenticated,
    isAdmin,
    isLoading,
    initializeAuth,
    login,
    register,
    logout,
    getCurrentUser,
    updateProfile,
    changePassword,
    refreshToken
  }
})
