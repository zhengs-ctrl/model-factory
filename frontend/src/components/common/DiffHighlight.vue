<template>
  <span :class="['diff-highlight', `diff-highlight-${variant}`, size]">
    <span v-if="showPrefix" class="diff-highlight__prefix">{{ prefix }}</span>
    <span v-if="hasValue" class="diff-highlight__value">
      <span v-if="isPositive" class="diff-highlight__positive">
        <el-icon><ArrowUp /></el-icon>
        {{ formattedValue }}
      </span>
      <span v-else-if="isNegative" class="diff-highlight__negative">
        <el-icon><ArrowDown /></el-icon>
        {{ formattedValue }}
      </span>
      <span v-else class="diff-highlight__neutral">{{ formattedValue }}</span>
    </span>
    <span v-if="suffix" class="diff-highlight__suffix">{{ suffix }}</span>
  </span>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'

interface Props {
  value?: number
  variant?: 'absolute' | 'percentage' | 'confidence'
  size?: 'small' | 'medium' | 'large'
  showPrefix?: boolean
  prefix?: string
  suffix?: string
  precision?: number
}

const props = withDefaults(defineProps<Props>(), {
  variant: 'absolute',
  size: 'medium',
  showPrefix: false,
  prefix: '',
  suffix: '',
  precision: 2,
})

const isPositive = computed(() => props.value !== undefined && props.value > 0)
const isNegative = computed(() => props.value !== undefined && props.value < 0)
const hasValue = computed(() => props.value !== undefined && props.value !== 0)

const formattedValue = computed(() => {
  if (!props.value && props.value !== 0) return '-'
  
  if (props.variant === 'percentage') {
    return `${props.value!.toFixed(props.precision)}%`
  }
  
  return props.value!.toFixed(props.precision)
})

const variant = computed(() => {
  if (props.variant === 'percentage' && hasValue.value) {
    return Math.abs(props.value!) > 10 ? 'highlight' : props.variant
  }
  return props.variant
})
</script>

<style scoped>
.diff-highlight {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-weight: 500;
}

.diff-highlight-small {
  font-size: 12px;
}

.diff-highlight-medium {
  font-size: 14px;
}

.diff-highlight-large {
  font-size: 16px;
}

.diff-highlight__prefix {
  color: #a8abb2;
  margin-right: 4px;
}

.diff-highlight__value {
  font-weight: 600;
}

.diff-highlight__suffix {
  color: #a8abb2;
  margin-left: 4px;
}

.diff-highlight__positive {
  color: #67C23A;
  display: flex;
  align-items: center;
  gap: 4px;
}

.diff-highlight__positive .el-icon {
  font-size: 12px;
}

.diff-highlight__negative {
  color: #F56C6C;
  display: flex;
  align-items: center;
  gap: 4px;
}

.diff-highlight__negative .el-icon {
  font-size: 12px;
}

.diff-highlight__neutral {
  color: #909399;
}

.diff-highlight-absolute {
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(0, 212, 255, 0.1);
  border: 1px solid rgba(0, 212, 255, 0.2);
}

.diff-highlight-percentage {
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(0, 212, 255, 0.1);
  border: 1px solid rgba(0, 212, 255, 0.2);
}

.diff-highlight-confidence {
  padding: 2px 6px;
  border-radius: 4px;
  background: rgba(255, 193, 7, 0.1);
  border: 1px solid rgba(255, 193, 7, 0.2);
}

.diff-highlight-percentage.diff-highlight-highlight {
  background: rgba(103, 194, 58, 0.1);
  border-color: rgba(103, 194, 58, 0.2);
  color: #67C23A;
}

.diff-highlight-percentage.diff-highlight-highlight.diff-highlight-negative {
  background: rgba(245, 108, 108, 0.1);
  border-color: rgba(245, 108, 108, 0.2);
  color: #F56C6C;
}
</style>
