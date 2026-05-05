import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface Message {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  title?: string
  description: string
  duration?: number
  closable: boolean
  showProgress?: boolean
  progress?: number
  position: 'top-right' | 'top-left' | 'bottom-right' | 'bottom-left'
  actions?: Array<{
    text: string
    type?: string
    action?: () => void
  }>
}

interface MessageState {
  messages: Message[]
}

export const useMessageStore = defineStore('message', () => {
  const messages = ref<Message[]>([])

  // 添加消息
  const addMessage = (message: Omit<Message, 'id'>) => {
    const id = Date.now().toString()
    const newMessage: Message = {
      id,
      type: 'info',
      title: '',
      description: '',
      duration: 3000,
      closable: true,
      position: 'top-right',
      ...message
    }

    messages.value.push(newMessage)

    // 自动关闭
    if (newMessage.duration && newMessage.duration > 0) {
      setTimeout(() => {
        removeMessage(id)
      }, newMessage.duration)
    }

    return id
  }

  // 移除消息
  const removeMessage = (id: string) => {
    const index = messages.value.findIndex(message => message.id === id)
    if (index !== -1) {
      messages.value.splice(index, 1)
    }
  }

  // 清空所有消息
  const clearMessages = () => {
    messages.value = []
  }

  // 成功消息
  const success = (message: string, duration?: number) => {
    return addMessage({
      type: 'success',
      title: '成功',
      description: message,
      duration
    })
  }

  // 错误消息
  const error = (message: string, duration?: number) => {
    return addMessage({
      type: 'error',
      title: '错误',
      description: message,
      duration: duration || 5000
    })
  }

  // 警告消息
  const warning = (message: string, duration?: number) => {
    return addMessage({
      type: 'warning',
      title: '警告',
      description: message,
      duration
    })
  }

  // 信息消息
  const info = (message: string, duration?: number) => {
    return addMessage({
      type: 'info',
      title: '提示',
      description: message,
      duration
    })
  }

  // 带操作的消息
  const actionable = (message: Omit<Message, 'id'>) => {
    return addMessage({
      ...message,
      duration: 0 // 不自动关闭
    })
  }

  // 更新消息进度
  const updateProgress = (id: string, progress: number, type?: 'success' | 'error' | 'warning' | 'info') => {
    const message = messages.value.find(m => m.id === id)
    if (message) {
      message.progress = Math.max(0, Math.min(100, progress))
      if (type) {
        message.type = type
      }
    }
  }

  // 获取消息数量
  const getMessageCount = () => {
    return messages.value.length
  }

  // 获取指定类型的消息数量
  const getMessageCountByType = (type: 'success' | 'error' | 'warning' | 'info') => {
    return messages.value.filter(message => message.type === type).length
  }

  return {
    messages,
    addMessage,
    removeMessage,
    clearMessages,
    success,
    error,
    warning,
    info,
    actionable,
    updateProgress,
    getMessageCount,
    getMessageCountByType
  }
})