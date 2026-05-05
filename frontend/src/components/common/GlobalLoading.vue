<template>
  <transition name="fade">
    <div v-if="visible" class="global-loading">
      <!-- 遮罩层 -->
      <div class="loading-overlay" @click="handleCancel"></div>
      
      <!-- 加载内容 -->
      <div class="loading-content">
        <!-- 加载动画 -->
        <div class="loading-spinner">
          <div class="spinner-container">
            <div class="spinner-circle"></div>
            <div class="spinner-circle"></div>
            <div class="spinner-circle"></div>
          </div>
        </div>
        
        <!-- 加载文本 -->
        <div class="loading-text">
          <h3>{{ title }}</h3>
          <p>{{ message }}</p>
        </div>
        
        <!-- 进度条 -->
        <div v-if="showProgress" class="progress-container">
          <el-progress
            :percentage="progress"
            :status="progressStatus"
            :show-text="false"
            :stroke-width="2"
          />
          <span class="progress-text">{{ progress }}%</span>
        </div>
        
        <!-- 操作按钮 -->
        <div v-if="showButtons" class="loading-actions">
          <el-button
            type="primary"
            size="small"
            @click="handleConfirm"
            :loading="confirmLoading"
          >
            {{ confirmText }}
          </el-button>
          <el-button
            size="small"
            @click="handleCancel"
          >
            {{ cancelText }}
          </el-button>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useLoadingStore } from '@/stores/loading'

interface Props {
  visible?: boolean
  title?: string
  message?: string
  showProgress?: boolean
  progress?: number
  progressStatus?: 'success' | 'exception' | 'warning' | 'default'
  showButtons?: boolean
  confirmText?: string
  cancelText?: string
  confirmLoading?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  visible: false,
  title: '加载中...',
  message: '请稍候，系统正在处理中',
  showProgress: false,
  progress: 0,
  progressStatus: 'default',
  showButtons: false,
  confirmText: '确认',
  cancelText: '取消',
  confirmLoading: false
})

const emit = defineEmits<{
  update: [value: boolean]
  confirm: []
  cancel: []
}>()

const loadingStore = useLoadingStore()

// 计算属性
const isVisible = computed({
  get: () => props.visible,
  set: (value) => emit('update', value)
})

// 方法
const handleConfirm = () => {
  emit('confirm')
}

const handleCancel = () => {
  emit('cancel')
}

// 监听store变化
watch(
  () => loadingStore.loading,
  (newLoading) => {
    isVisible.value = newLoading
  },
  { immediate: true }
)
</script>

<style scoped>
.global-loading {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
  display: flex;
  align-items: center;
  justify-content: center;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
}

.loading-content {
  position: relative;
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid rgba(0, 212, 255, 0.3);
  border-radius: 12px;
  padding: 32px;
  min-width: 320px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
  animation: slideIn 0.3s ease-out;
}

.loading-spinner {
  display: flex;
  justify-content: center;
  margin-bottom: 24px;
}

.spinner-container {
  position: relative;
  width: 60px;
  height: 60px;
}

.spinner-circle {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  border: 3px solid transparent;
  border-top: 3px solid #00d4ff;
  animation: spin 1.5s linear infinite;
}

.spinner-circle:nth-child(1) {
  animation-delay: 0s;
}

.spinner-circle:nth-child(2) {
  animation-delay: 0.5s;
  border-top-color: rgba(0, 212, 255, 0.5);
}

.spinner-circle:nth-child(3) {
  animation-delay: 1s;
  border-top-color: rgba(0, 212, 255, 0.3);
}

.loading-text {
  text-align: center;
  margin-bottom: 24px;
}

.loading-text h3 {
  font-size: 18px;
  font-weight: 600;
  color: #e4e7ed;
  margin: 0 0 8px 0;
}

.loading-text p {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

.progress-container {
  margin-bottom: 24px;
}

.progress-text {
  font-size: 12px;
  color: #909399;
  text-align: center;
  margin-top: 8px;
}

.loading-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
}

/* 动画 */
@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: scale(0.9);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 响应式设计 */
@media (max-width: 480px) {
  .loading-content {
    margin: 16px;
    min-width: auto;
    max-width: calc(100vw - 32px);
  }
  
  .loading-text h3 {
    font-size: 16px;
  }
  
  .loading-text p {
    font-size: 12px;
  }
  
  .loading-actions {
    flex-direction: column;
  }
}
</style>