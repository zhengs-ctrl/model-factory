<template>
  <transition name="fade">
    <div v-if="visible" class="global-confirm">
      <!-- 遮罩层 -->
      <div class="confirm-overlay" @click="handleCancel"></div>
      
      <!-- 确认框内容 -->
      <div class="confirm-content">
        <!-- 图标 -->
        <div class="confirm-icon" :class="iconClass">
          <el-icon size="48">
            <component :is="icon" />
          </el-icon>
        </div>
        
        <!-- 标题 -->
        <h3 class="confirm-title">{{ title }}</h3>
        
        <!-- 描述 -->
        <div class="confirm-description">
          <p>{{ description }}</p>
          <div v-if="additionalInfo" class="confirm-additional">
            <div v-if="typeof additionalInfo === 'string'">{{ additionalInfo }}</div>
            <div v-else class="confirm-info-list">
              <div v-for="(item, index) in additionalInfo" :key="index" class="confirm-info-item">
                <el-icon><InfoFilled /></el-icon>
                <span>{{ item }}</span>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 输入框 -->
        <div v-if="showInput" class="confirm-input">
          <el-input
            v-model="inputValue"
            :type="inputType"
            :placeholder="inputPlaceholder"
            :rows="inputRows"
            :maxlength="inputMaxlength"
            :disabled="inputDisabled"
            @keyup.enter="handleConfirm"
            @keyup.esc="handleCancel"
          />
        </div>
        
        <!-- 底部操作按钮 -->
        <div class="confirm-actions">
          <el-button
            size="large"
            @click="handleCancel"
            :loading="cancelLoading"
          >
            {{ cancelText }}
          </el-button>
          <el-button
            type="primary"
            size="large"
            @click="handleConfirm"
            :loading="confirmLoading"
            :disabled="confirmDisabled"
          >
            {{ confirmText }}
          </el-button>
        </div>
        
        <!-- 帮助信息 -->
        <div v-if="helpText" class="confirm-help">
          <el-alert
            :title="helpText"
            type="info"
            :closable="false"
            show-icon
            size="small"
          />
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useConfirmStore } from '@/stores/confirm'
import { InfoFilled } from '@element-plus/icons-vue'

interface Props {
  visible?: boolean
  title?: string
  description?: string
  type?: 'success' | 'error' | 'warning' | 'info'
  icon?: string
  confirmText?: string
  cancelText?: string
  confirmLoading?: boolean
  cancelLoading?: boolean
  confirmDisabled?: boolean
  showInput?: boolean
  inputType?: 'text' | 'password' | 'textarea'
  inputPlaceholder?: string
  inputValue?: string
  inputRows?: number
  inputMaxlength?: number
  inputDisabled?: boolean
  additionalInfo?: string | string[]
  helpText?: string
  closeOnConfirm?: boolean
  closeOnCancel?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  visible: false,
  title: '确认操作',
  description: '您确定要执行此操作吗？',
  type: 'warning',
  icon: '',
  confirmText: '确认',
  cancelText: '取消',
  confirmLoading: false,
  cancelLoading: false,
  confirmDisabled: false,
  showInput: false,
  inputType: 'text',
  inputPlaceholder: '',
  inputValue: '',
  inputRows: 3,
  inputMaxlength: 500,
  inputDisabled: false,
  additionalInfo: undefined,
  helpText: '',
  closeOnConfirm: true,
  closeOnCancel: true
})

const emit = defineEmits<{
  update: [value: boolean]
  confirm: [value: string | undefined]
  cancel: []
}>()

const confirmStore = useConfirmStore()

// 响应式数据
const inputValue = ref(props.inputValue)

// 计算属性
const visible = computed({
  get: () => props.visible,
  set: (value) => emit('update', value)
})

const icon = computed(() => {
  if (props.icon) return props.icon
  switch (props.type) {
    case 'success':
      return 'CircleCheckFilled'
    case 'error':
      return 'CircleCloseFilled'
    case 'warning':
      return 'WarningFilled'
    case 'info':
    default:
      return 'InfoFilled'
  }
})

const iconClass = computed(() => {
  return `confirm-icon-${props.type}`
})

// 方法
const handleConfirm = () => {
  if (props.confirmLoading) return
  
  if (props.closeOnConfirm) {
    visible.value = false
  }
  
  emit('confirm', inputValue.value)
}

const handleCancel = () => {
  if (props.cancelLoading) return
  
  if (props.closeOnCancel) {
    visible.value = false
  }
  
  emit('cancel')
}

// 监听输入值变化
watch(
  () => props.inputValue,
  (newValue) => {
    inputValue.value = newValue
  }
)

// 键盘快捷键
const handleKeydown = (event: KeyboardEvent) => {
  if (!visible.value) return
  
  switch (event.key) {
    case 'Escape':
      handleCancel()
      break
    case 'Enter':
      if (props.showInput && !event.shiftKey) {
        event.preventDefault()
        handleConfirm()
      }
      break
  }
}

// 生命周期
onMounted(() => {
  document.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  document.removeEventListener('keydown', handleKeydown)
})

// 监听store变化
watch(
  () => confirmStore.confirmVisible,
  (newVisible) => {
    visible.value = newVisible
  },
  { immediate: true }
)
</script>

<style scoped>
.global-confirm {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 4000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.confirm-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
}

.confirm-content {
  position: relative;
  background: linear-gradient(135deg, #1a2332 0%, #0f1419 100%);
  border: 1px solid rgba(0, 212, 255, 0.3);
  border-radius: 16px;
  padding: 32px;
  min-width: 480px;
  max-width: 600px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
  animation: slideIn 0.3s ease-out;
}

.confirm-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24px;
  border-radius: 50%;
  width: 80px;
  height: 80px;
}

.confirm-icon.confirm-icon-success {
  background: rgba(52, 211, 153, 0.2);
}

.confirm-icon.confirm-icon-error {
  background: rgba(239, 68, 68, 0.2);
}

.confirm-icon.confirm-icon-warning {
  background: rgba(245, 158, 11, 0.2);
}

.confirm-icon.confirm-icon-info {
  background: rgba(0, 212, 255, 0.2);
}

.confirm-icon :deep(.el-icon) {
  color: white;
}

.confirm-title {
  font-size: 20px;
  font-weight: 600;
  color: #e4e7ed;
  margin: 0 0 16px 0;
  text-align: center;
}

.confirm-description {
  margin-bottom: 24px;
  text-align: center;
}

.confirm-description p {
  font-size: 16px;
  color: #909399;
  margin: 0 0 16px 0;
  line-height: 1.6;
}

.confirm-additional {
  margin-top: 16px;
}

.confirm-info-list {
  text-align: left;
  margin-top: 16px;
}

.confirm-info-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 8px;
  color: #909399;
  font-size: 14px;
}

.confirm-info-item :deep(.el-icon) {
  color: #00d4ff;
  margin-top: 2px;
}

.confirm-input {
  margin-bottom: 24px;
}

.confirm-input :deep(.el-input__inner) {
  background: rgba(0, 212, 255, 0.05);
  border: 1px solid rgba(0, 212, 255, 0.2);
  color: #e4e7ed;
}

.confirm-input :deep(.el-input__inner)::placeholder {
  color: #909399;
}

.confirm-input :deep(.el-textarea__inner) {
  background: rgba(0, 212, 255, 0.05);
  border: 1px solid rgba(0, 212, 255, 0.2);
  color: #e4e7ed;
  min-height: 80px;
}

.confirm-input :deep(.el-textarea__inner)::placeholder {
  color: #909399;
}

.confirm-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-bottom: 24px;
}

.confirm-actions :deep(.el-button) {
  min-width: 120px;
  height: 44px;
  font-size: 16px;
  font-weight: 500;
}

.confirm-help {
  margin-top: 16px;
}

/* 动画 */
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

@keyframes slideOut {
  from {
    opacity: 1;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(0.9);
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
@media (max-width: 768px) {
  .confirm-content {
    margin: 16px;
    min-width: auto;
    max-width: calc(100vw - 32px);
  }
  
  .confirm-icon {
    width: 60px;
    height: 60px;
    margin-bottom: 20px;
  }
  
  .confirm-title {
    font-size: 18px;
  }
  
  .confirm-description p {
    font-size: 14px;
  }
  
  .confirm-actions {
    flex-direction: column;
  }
  
  .confirm-actions :deep(.el-button) {
    width: 100%;
    min-width: auto;
  }
}

@media (max-width: 480px) {
  .confirm-content {
    padding: 24px;
  }
  
  .confirm-description p {
    font-size: 13px;
  }
}
</style>