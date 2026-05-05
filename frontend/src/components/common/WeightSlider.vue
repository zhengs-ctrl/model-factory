<template>
  <div class="weight-slider">
    <div class="weight-slider__header">
      <label class="weight-slider__label">{{ label }}</label>
      <div class="weight-slider__value">
        <span class="weight-slider__number">{{ currentValue }}</span>
        <span class="weight-slider__suffix">%</span>
      </div>
    </div>

    <el-slider
      v-model="currentValue"
      :min="0"
      :max="100"
      :step="step"
      :disabled="disabled"
      :show-tooltip="false"
      class="weight-slider__input"
      @change="handleChange"
    />

    <div class="weight-slider__footer">
      <div class="weight-slider__range">
        <span class="range-min">0</span>
        <el-icon class="range-icon" :size="14" color="#a8abb2">
          <Minus />
        </el-icon>
        <span class="range-max">100</span>
      </div>

      <div v-if="description" class="weight-slider__description">
        {{ description }}
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Minus } from '@element-plus/icons-vue'

interface Props {
  label: string
  modelValue: number
  step?: number
  disabled?: boolean
  description?: string
}

const props = withDefaults(defineProps<Props>(), {
  step: 1,
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: number]
  change: [value: number]
}>()

const currentValue = ref(props.modelValue)

watch(
  () => props.modelValue,
  (newVal) => {
    currentValue.value = newVal
  },
)

const handleChange = (value: number) => {
  emit('update:modelValue', value)
  emit('change', value)
}
</script>

<style scoped>
.weight-slider {
  padding: 16px;
  background: #151c24;
  border: 1px solid #2c3e50;
  border-radius: 8px;
}

.weight-slider__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.weight-slider__label {
  font-size: 14px;
  font-weight: 500;
  color: #e4e7ed;
}

.weight-slider__value {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.weight-slider__number {
  font-size: 20px;
  font-weight: 600;
  color: #00d4ff;
}

.weight-slider__suffix {
  font-size: 12px;
  color: #a8abb2;
}

.weight-slider__input {
  margin-bottom: 12px;
}

.weight-slider__input :deep(.el-slider__runway) {
  background: #1b2530;
  height: 8px;
}

.weight-slider__input :deep(.el-slider__bar) {
  background: linear-gradient(90deg, #00d4ff, #0099cc);
  height: 8px;
}

.weight-slider__input :deep(.el-slider__button) {
  width: 20px;
  height: 20px;
  border: 3px solid #00d4ff;
  background: #0f1419;
  box-shadow: 0 0 10px rgba(0, 212, 255, 0.3);
  transition: all 0.3s ease;
}

.weight-slider__input :deep(.el-slider__button:hover) {
  transform: scale(1.2);
  box-shadow: 0 0 15px rgba(0, 212, 255, 0.5);
}

.weight-slider__input :deep(.el-slider__button.dragging) {
  transform: scale(1.1);
}

.weight-slider__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.weight-slider__range {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: #a8abb2;
}

.weight-slider__description {
  font-size: 12px;
  color: #7f8c8d;
  max-width: 200px;
  text-align: right;
}

.weight-slider__input.is-disabled :deep(.el-slider__bar) {
  background: #2c3e50;
}

.weight-slider__input.is-disabled :deep(.el-slider__button) {
  border-color: #2c3e50;
  box-shadow: none;
}
</style>
