<template>
  <transition-group name="message" tag="div" class="global-message-container">
    <div
      v-for="message in messages"
      :key="message.id"
      :class="[
        'message-item',
        `message-${message.type}`,
        `message-${message.position}`,
        { 'message-closable': message.closable }
      ]"
      :style="{ top: message.offsetTop + 'px' }"
    >
      <!-- 消息内容 -->
      <div class="message-content">
        <!-- 图标 -->
        <div class="message-icon">
          <el-icon>
            <component :is="getMessageIcon(message.type)" />
          </el-icon>
        </div>
        
        <!-- 消息文本 -->
        <div class="message-text">
          <h4 v-if="message.title" class="message-title">{{ message.title }}</h4>
          <p class="message-description">{{ message.description }}</p>
        </div>
        
        <!-- 关闭按钮 -->
        <el-button
          v-if="message.closable"
          type="text"
          size="small"
          class="message-close"
          @click="closeMessage(message.id)"
        >
          <el-icon><Close /></el-icon>
        </el-button>
      </div>
      
      <!-- 操作按钮 -->
      <div v-if="message.actions && message.actions.length > 0" class="message-actions">
        <el-button
          v-for="action in message.actions"
          :key="action.text"
          size="small"
          :type="action.type || 'default'"
          @click="handleAction(action, message.id)"
        >
          {{ action.text }}
        </el-button>
      </div>
      
      <!-- 进度条 -->
      <div v-if="message.showProgress && message.progress" class="message-progress">
        <el-progress
          :percentage="message.progress"
          :status="getProgressStatus(message.type)"
          :show-text="false"
          :stroke-width="2"
        />
      </div>
    </div>
  </transition-group>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useMessageStore } from '@/stores/message'
import { ElMessage as ElMessageBox } from 'element-plus'

// 图标导入
import {
  SuccessFilled as Success,
  CircleCloseFilled as Error,
  InfoFilled as Info,
  WarningFilled as Warning,
  Close
} from '@element-plus/icons-vue'

interface Message {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  title?: string
  description: string
  position: 'top-right' | 'top-left' | 'bottom-right' | 'bottom-left'
  duration?: number
  closable: boolean
  showProgress?: boolean
  progress?: number
  actions?: Array<{
    text: string
    type?: string
    action?: () => void
  }>
  offsetTop?: number
}

const messageStore = useMessageStore()

// 响应式数据
const messages = computed(() => {
  return messageStore.messages
})

// 方法
const getMessageIcon = (type: string) => {
  switch (type) {
    case 'success':
      return Success
    case 'error':
      return Error
    case 'warning':
      return Warning
    case 'info':
    default:
      return Info
  }
}

const getProgressStatus = (type: string) => {
  switch (type) {
    case 'success':
      return 'success' as const
    case 'error':
      return 'exception' as const
    case 'warning':
      return 'warning' as const
    default:
      return 'default' as const
  }
}

const closeMessage = (id: string) => {
  messageStore.removeMessage(id)
}

const handleAction = (action: any, messageId: string) => {
  if (action.action) {
    action.action()
  }
  closeMessage(messageId)
}

// 监听全局消息
const handleGlobalMessage = (message: any) => {
  let position = 'top-right'
  let offsetTop = 0
  
  // 计算位置偏移
  const existingMessages = messages.value.filter(m => m.position === position)
  if (existingMessages.length > 0) {
    offsetTop = existingMessages.length * 60 // 每个消息高度60px
  }
  
  messageStore.addMessage({
    ...message,
    position,
    offsetTop,
    id: Date.now().toString()
  })
  
  // 自动关闭
  if (message.duration && message.duration > 0) {
    setTimeout(() => {
      closeMessage(message.id || Date.now().toString())
    }, message.duration)
  }
}

// 注册全局方法
const showSuccess = (message: string) => {
  handleGlobalMessage({
    type: 'success',
    description: message,
    duration: 3000
  })
}

const showError = (message: string) => {
  handleGlobalMessage({
    type: 'error',
    description: message,
    duration: 5000
  })
}

const showWarning = (message: string) => {
  handleGlobalMessage({
    type: 'warning',
    description: message,
    duration: 4000
  })
}

const showInfo = (message: string) => {
  handleGlobalMessage({
    type: 'info',
    description: message,
    duration: 3000
  })
}

// 生命周期
onMounted(() => {
  // 注册到全局
  window.$message = {
    success: showSuccess,
    error: showError,
    warning: showWarning,
    info: showInfo
  }
  
  // 替换Element Plus的消息
  window.$messagebox = {
    success: (message: string) => ElMessageBox.success(message),
    error: (message: string) => ElMessageBox.error(message),
    warning: (message: string) => ElMessageBox.warning(message),
    info: (message: string) => ElMessageBox.info(message)
  }
})

onUnmounted(() => {
  // 清理全局方法
  delete window.$message
  delete window.$messagebox
})
</script>

<style scoped>
.global-message-container {
  position: fixed;
  z-index: 3000;
  pointer-events: none;
}

.global-message-container.top-right {
  top: 16px;
  right: 16px;
}

.global-message-container.top-left {
  top: 16px;
  left: 16px;
}

.global-message-container.bottom-right {
  bottom: 16px;
  right: 16px;
}

.global-message-container.bottom-left {
  bottom: 16px;
  left: 16px;
}

.message-item {
  position: absolute;
  min-width: 300px;
  max-width: 400px;
  margin-bottom: 12px;
  pointer-events: auto;
  animation: slideIn 0.3s ease-out;
}

.message-item.message-closable {
  padding-right: 40px;
}

.message-content {
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.message-icon {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.message-icon :deep(.el-icon) {
  font-size: 16px;
  color: white;
}

.message-text {
  flex: 1;
  min-width: 0;
}

.message-title {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 4px 0;
  color: #e4e7ed;
}

.message-description {
  font-size: 13px;
  color: #909399;
  margin: 0;
  line-height: 1.4;
}

.message-close {
  flex-shrink: 0;
  color: #909399;
  padding: 4px;
  border-radius: 4px;
}

.message-close:hover {
  color: #e4e7ed;
  background: rgba(0, 212, 255, 0.1);
}

.message-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  justify-content: flex-end;
}

.message-progress {
  margin-top: 12px;
}

/* 不同类型消息的颜色 */
.message-item.message-success .message-content {
  border-color: rgba(52, 211, 153, 0.3);
  background: linear-gradient(135deg, rgba(52, 211, 153, 0.1) 0%, rgba(15, 20, 25, 0.9) 100%);
}

.message-item.message-success .message-icon {
  background: rgba(52, 211, 153, 0.2);
}

.message-item.message-error .message-content {
  border-color: rgba(239, 68, 68, 0.3);
  background: linear-gradient(135deg, rgba(239, 68, 68, 0.1) 0%, rgba(15, 20, 25, 0.9) 100%);
}

.message-item.message-error .message-icon {
  background: rgba(239, 68, 68, 0.2);
}

.message-item.message-warning .message-content {
  border-color: rgba(245, 158, 11, 0.3);
  background: linear-gradient(135deg, rgba(245, 158, 11, 0.1) 0%, rgba(15, 20, 25, 0.9) 100%);
}

.message-item.message-warning .message-icon {
  background: rgba(245, 158, 11, 0.2);
}

.message-item.message-info .message-content {
  border-color: rgba(0, 212, 255, 0.3);
  background: linear-gradient(135deg, rgba(0, 212, 255, 0.1) 0%, rgba(15, 20, 25, 0.9) 100%);
}

.message-item.message-info .message-icon {
  background: rgba(0, 212, 255, 0.2);
}

/* 动画 */
@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateX(20px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@keyframes slideOut {
  from {
    opacity: 1;
    transform: translateX(0);
  }
  to {
    opacity: 0;
    transform: translateX(20px);
  }
}

/* 过渡动画 */
.message-enter-active {
  animation: slideIn 0.3s ease-out;
}

.message-leave-active {
  animation: slideOut 0.3s ease-in;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .message-item {
    min-width: calc(100vw - 32px);
    max-width: calc(100vw - 32px);
    margin: 0 16px;
  }
  
  .global-message-container.top-right,
  .global-message-container.top-left,
  .global-message-container.bottom-right,
  .global-message-container.bottom-left {
    left: 16px;
    right: 16px;
  }
  
  .global-message-container.top-right,
  .global-message-container.top-left {
    top: 16px;
  }
  
  .global-message-container.bottom-right,
  .global-message-container.bottom-left {
    bottom: 16px;
  }
}
</style>