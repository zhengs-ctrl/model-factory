<template>
  <SectionPanel title="Baseline 选择">
    <div class="baseline-selector">
      <div class="baseline-selector__models">
        <div
          v-for="model in models"
          :key="model.id"
          class="baseline-option"
          :class="{
            'baseline-option-selected': selectedModel === model.id,
          }"
          @click="selectModel(model.id)"
        >
          <div class="baseline-content">
            <div class="baseline-info">
              <div class="baseline-name">
                <span class="baseline-name-text">{{ model.name }}</span>
                <span v-if="model.isBaseline" class="baseline-badge">Baseline</span>
              </div>
              <div class="baseline-accuracy">{{ model.accuracy }}</div>
            </div>
            <div class="baseline-metrics">
              <div class="metric">
                <span class="metric-label">FPS</span>
                <span class="metric-value">{{ model.fps }}</span>
              </div>
              <div class="metric">
                <span class="metric-label">Params</span>
                <span class="metric-value">{{ model.params }}</span>
              </div>
              <div class="metric">
                <span class="metric-label">Size</span>
                <span class="metric-value">{{ model.size }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="baseline-selector__actions">
        <el-button
          type="primary"
          :disabled="!selectedModel"
          @click="confirmSelection"
        >
          确认选择
        </el-button>
      </div>
    </div>
  </SectionPanel>
</template>

<script setup lang="ts">
import { ref } from 'vue'

interface Model {
  id: string
  name: string
  accuracy: string
  fps: string
  params: string
  size: string
  isBaseline?: boolean
}

interface Props {
  models: Model[]
}

const props = defineProps<Props>()

const emit = defineEmits<{
  select: [modelId: string]
}>()

const selectedModel = ref<string>('')

const selectModel = (modelId: string) => {
  selectedModel.value = modelId
}

const confirmSelection = () => {
  if (selectedModel.value) {
    emit('select', selectedModel.value)
  }
}
</script>

<style scoped>
.baseline-selector {
  padding: 4px;
}

.baseline-selector__models {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 20px;
}

.baseline-option {
  padding: 16px;
  background: #1b2530;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.baseline-option:hover {
  border-color: #00d4ff;
  background: rgba(0, 212, 255, 0.05);
}

.baseline-option-selected {
  border-color: #00d4ff;
  background: rgba(0, 212, 255, 0.1);
  box-shadow: 0 0 20px rgba(0, 212, 255, 0.15);
}

.baseline-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.baseline-info {
  flex: 1;
}

.baseline-name {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.baseline-name-text {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
}

.baseline-badge {
  padding: 2px 8px;
  background: rgba(103, 194, 58, 0.2);
  border: 1px solid #67C23A;
  color: #67C23A;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.baseline-accuracy {
  font-size: 24px;
  font-weight: 600;
  color: #00d4ff;
}

.baseline-metrics {
  display: flex;
  gap: 20px;
}

.metric {
  text-align: center;
}

.metric-label {
  display: block;
  font-size: 12px;
  color: #a8abb2;
  margin-bottom: 4px;
}

.metric-value {
  font-size: 14px;
  font-weight: 500;
  color: #e4e7ed;
}

.baseline-selector__actions {
  display: flex;
  justify-content: flex-end;
}
</style>