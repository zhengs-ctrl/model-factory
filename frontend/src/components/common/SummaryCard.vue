<template>
  <div :class="['summary-card', `summary-card-${size}`]">
    <div class="summary-card__header">
      <div class="summary-card__title">
        <slot name="icon">
          <el-icon v-if="icon" :size="iconSize" :color="iconColor">
            <component :is="icon" />
          </el-icon>
        </slot>
        <span class="summary-card__label">{{ title }}</span>
      </div>
      <div v-if="trend" class="summary-card__trend">
        <el-icon v-if="trend > 0" :size="12" color="#16A34A">
          <ArrowUp />
        </el-icon>
        <el-icon v-else-if="trend < 0" :size="12" color="#DC2626">
          <ArrowDown />
        </el-icon>
        <span :class="['trend-value', trend > 0 ? 'trend-up' : trend < 0 ? 'trend-down' : '']">
          {{ Math.abs(trend) }}%
        </span>
      </div>
    </div>

    <div class="summary-card__body">
      <div class="summary-card__value">
        <span class="summary-card__number">{{ formattedValue }}</span>
        <span v-if="unit" class="summary-card__unit">{{ unit }}</span>
      </div>
      <div v-if="description" class="summary-card__description">
        {{ description }}
      </div>
    </div>

    <div v-if="$slots.extra" class="summary-card__extra">
      <slot name="extra" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ArrowUp, ArrowDown } from '@element-plus/icons-vue'

interface Props {
  title: string
  value: number | string
  unit?: string
  description?: string
  icon?: any
  iconColor?: string
  trend?: number
  size?: 'small' | 'medium' | 'large'
  shadow?: 'never' | 'hover' | 'always'
  format?: 'number' | 'percent' | 'currency'
}

const props = withDefaults(defineProps<Props>(), {
  size: 'medium',
  shadow: 'never',
  format: 'number',
})

const iconSize = computed(() => {
  const sizeMap = { small: 18, medium: 20, large: 24 }
  return sizeMap[props.size]
})

const formattedValue = computed(() => {
  if (typeof props.value === 'string') return props.value
  if (props.format === 'percent') return `${props.value}%`
  if (props.format === 'currency') {
    return new Intl.NumberFormat('zh-CN', {
      style: 'currency',
      currency: 'CNY',
    }).format(props.value)
  }
  if (props.value >= 100000000) return `${(props.value / 100000000).toFixed(1)}亿`
  if (props.value >= 10000) return `${(props.value / 10000).toFixed(1)}万`
  if (props.value >= 1000) return `${(props.value / 1000).toFixed(1)}k`
  return new Intl.NumberFormat('zh-CN', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  }).format(props.value)
})
</script>

<style scoped>
.summary-card {
  padding: 20px;
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 18px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.94), rgba(255, 255, 255, 0.84)),
    rgba(255, 255, 255, 0.84);
  box-shadow: 0 12px 24px rgba(16, 35, 63, 0.06);
  transition:
    transform 180ms cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1),
    border-color 180ms cubic-bezier(0.16, 1, 0.3, 1);
}

.summary-card:hover {
  transform: translateY(-2px);
  border-color: rgba(21, 94, 239, 0.12);
  box-shadow: 0 18px 40px rgba(16, 35, 63, 0.1);
}

.summary-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.summary-card__title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.summary-card__label {
  color: #55657d;
  font-size: 13px;
  font-weight: 500;
}

.summary-card__trend {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 999px;
  background: rgba(21, 94, 239, 0.08);
  font-size: 12px;
}

.trend-value {
  font-weight: 600;
}

.trend-up {
  color: #16a34a;
}

.trend-down {
  color: #dc2626;
}

.summary-card__body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.summary-card__value {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.summary-card__number {
  color: #10233f;
  font-size: 30px;
  font-weight: 600;
  line-height: 1;
}

.summary-card__unit {
  color: #55657d;
  font-size: 14px;
}

.summary-card__description {
  color: #7d8ba1;
  font-size: 12px;
  line-height: 1.5;
}

.summary-card__extra {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid rgba(15, 23, 42, 0.06);
}

.summary-card-small .summary-card__number {
  font-size: 22px;
}

.summary-card-large .summary-card__number {
  font-size: 34px;
}
</style>
