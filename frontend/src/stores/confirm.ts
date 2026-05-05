import { defineStore } from 'pinia'
import { ref } from 'vue'

interface ConfirmState {
  confirmVisible: boolean
  confirmTitle: string
  confirmDescription: string
  confirmType: 'success' | 'error' | 'warning' | 'info'
  confirmIcon: string
  confirmText: string
  cancelText: string
  confirmLoading: boolean
  cancelLoading: boolean
  confirmDisabled: boolean
  showInput: boolean
  inputType: 'text' | 'password' | 'textarea'
  inputPlaceholder: string
  inputValue: string
  inputRows: number
  inputMaxlength: number
  inputDisabled: boolean
  additionalInfo: string | string[] | null
  helpText: string
  closeOnConfirm: boolean
  closeOnCancel: boolean
  confirmPromise: Promise<any> | null
}

export const useConfirmStore = defineStore('confirm', () => {
  const confirmVisible = ref(false)
  const confirmTitle = ref('确认操作')
  const confirmDescription = ref('您确定要执行此操作吗？')
  const confirmType = ref<'success' | 'error' | 'warning' | 'info'>('warning')
  const confirmIcon = ref('')
  const confirmText = ref('确认')
  const cancelText = ref('取消')
  const confirmLoading = ref(false)
  const cancelLoading = ref(false)
  const confirmDisabled = ref(false)
  const showInput = ref(false)
  const inputType = ref<'text' | 'password' | 'textarea'>('text')
  const inputPlaceholder = ref('')
  const inputValue = ref('')
  const inputRows = ref(3)
  const inputMaxlength = ref(500)
  const inputDisabled = ref(false)
  const additionalInfo = ref<string | string[] | null>(null)
  const helpText = ref('')
  const closeOnConfirm = ref(true)
  const closeOnCancel = ref(true)
  const confirmPromise = ref<Promise<any> | null>(null)

  // 显示确认对话框
  const showConfirm = (options?: Partial<ConfirmState>) => {
    // 重置状态
    confirmVisible.value = true
    confirmTitle.value = '确认操作'
    confirmDescription.value = '您确定要执行此操作吗？'
    confirmType.value = 'warning'
    confirmIcon.value = ''
    confirmText.value = '确认'
    cancelText.value = '取消'
    confirmLoading.value = false
    cancelLoading.value = false
    confirmDisabled.value = false
    showInput.value = false
    inputType.value = 'text'
    inputPlaceholder.value = ''
    inputValue.value = ''
    inputRows.value = 3
    inputMaxlength.value = 500
    inputDisabled.value = false
    additionalInfo.value = null
    helpText.value = ''
    closeOnConfirm.value = true
    closeOnCancel.value = true

    // 应用选项
    if (options) {
      Object.assign(
        {
          confirmTitle,
          confirmDescription,
          confirmType,
          confirmIcon,
          confirmText,
          cancelText,
          confirmLoading,
          cancelLoading,
          confirmDisabled,
          showInput,
          inputType,
          inputPlaceholder,
          inputValue,
          inputRows,
          inputMaxlength,
          inputDisabled,
          additionalInfo,
          helpText,
          closeOnConfirm,
          closeOnCancel
        },
        options
      )
    }

    // 创建Promise
    confirmPromise.value = new Promise((resolve, reject) => {
      window.confirmResolve = resolve
      window.confirmReject = reject
    })

    return confirmPromise.value
  }

  // 隐藏确认对话框
  const hideConfirm = () => {
    confirmVisible.value = false
    window.confirmResolve = null
    window.confirmReject = null
    confirmPromise.value = null
  }

  // 确认操作
  const confirm = (value?: string) => {
    if (confirmPromise.value) {
      confirmPromise.value.resolve(value)
      if (closeOnConfirm.value) {
        hideConfirm()
      }
    }
  }

  // 取消操作
  const cancel = () => {
    if (confirmPromise.value) {
      confirmPromise.value.reject(new Error('Cancelled'))
      if (closeOnCancel.value) {
        hideConfirm()
      }
    }
  }

  // 设置确认状态
  const setConfirmLoading = (loading: boolean) => {
    confirmLoading.value = loading
  }

  // 设置取消状态
  const setCancelLoading = (loading: boolean) => {
    cancelLoading.value = loading
  }

  // 禁用确认按钮
  const disableConfirm = (disabled: boolean) => {
    confirmDisabled.value = disabled
  }

  // 更新输入值
  const updateInputValue = (value: string) => {
    inputValue.value = value
  }

  // 快捷方法
  const showSuccessConfirm = (description: string, title?: string) => {
    return showConfirm({
      confirmTitle: title || '成功',
      confirmDescription: description,
      confirmType: 'success'
    })
  }

  const showErrorConfirm = (description: string, title?: string) => {
    return showConfirm({
      confirmTitle: title || '错误',
      confirmDescription: description,
      confirmType: 'error'
    })
  }

  const showWarningConfirm = (description: string, title?: string) => {
    return showConfirm({
      confirmTitle: title || '警告',
      confirmDescription: description,
      confirmType: 'warning'
    })
  }

  const showInfoConfirm = (description: string, title?: string) => {
    return showConfirm({
      confirmTitle: title || '提示',
      confirmDescription: description,
      confirmType: 'info'
    })
  }

  // 显示带输入的确认对话框
  const showConfirmWithInput = (
    description: string,
    options?: {
      placeholder?: string
      type?: 'text' | 'password' | 'textarea'
      value?: string
      rows?: number
      maxlength?: number
    }
  ) => {
    showConfirm({
      confirmDescription: description,
      showInput: true,
      inputType: options?.type || 'text',
      inputPlaceholder: options?.placeholder || '',
      inputValue: options?.value || '',
      inputRows: options?.rows || 3,
      inputMaxlength: options?.maxlength || 500
    })
  }

  // 显示带额外信息的确认对话框
  const showConfirmWithInfo = (
    description: string,
    additionalInfo: string | string[],
    options?: Partial<ConfirmState>
  ) => {
    showConfirm({
      confirmDescription: description,
      additionalInfo: additionalInfo,
      ...options
    })
  }

  // 注册全局方法
  window.confirmResolve = null
  window.confirmReject = null

  return {
    confirmVisible,
    confirmTitle,
    confirmDescription,
    confirmType,
    confirmIcon,
    confirmText,
    cancelText,
    confirmLoading,
    cancelLoading,
    confirmDisabled,
    showInput,
    inputType,
    inputPlaceholder,
    inputValue,
    inputRows,
    inputMaxlength,
    inputDisabled,
    additionalInfo,
    helpText,
    closeOnConfirm,
    closeOnCancel,
    confirmPromise,
    showConfirm,
    hideConfirm,
    confirm,
    cancel,
    setConfirmLoading,
    setCancelLoading,
    disableConfirm,
    updateInputValue,
    showSuccessConfirm,
    showErrorConfirm,
    showWarningConfirm,
    showInfoConfirm,
    showConfirmWithInput,
    showConfirmWithInfo
  }
})