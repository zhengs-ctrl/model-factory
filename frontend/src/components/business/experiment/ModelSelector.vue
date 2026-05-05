<template>
  <SectionPanel title="模型选择" icon="Collection">
    <div class="model-selector">
      <div class="model-selector__actions">
        <el-button-group>
          <el-button
            :icon="Select"
            size="small"
            @click="selectAll"
          >
            全选
          </el-button>
          <el-button
            :icon="Close"
            size="small"
            @click="deselectAll"
          >
            反选
          </el-button>
        </el-button-group>
        <el-button
          v-if="showBaseline"
          :icon="Check"
          type="primary"
          size="small"
          @click="setBaseline"
          :disabled="!selectedModel"
        >
          设为Baseline
        </el-button>
      </div>

      <div class="model-selector__list">
        <el-checkbox-group v-model="selectedModels">
          <div
            v-for="model in models"
            :key="model.id"
            class="model-item"
            :class="{
              'model-item-selected': selectedModels.includes(model.id),
              'model-item-baseline': baselineModel === model.id,
            }"
            @click="toggleModel(model.id)"
          >
            <el-checkbox
              :model-value="selectedModels.includes(model.id)"
              @change="(checked) => handleSelect(model.id, checked)"
              @click.stop
            >
              <div class="model-checkbox-content">
                <div class="model-info">
                  <div class="model-name">{{ model.name }}</div>
                  <div class="model-subtitle">
                    <span class="model-precision">{{ model.precision }}</span>
                    <span class="model-size">• {{ model.size }}</span>
                    <span class="model-fps">• {{ model.fps }} FPS</span>
                  </div>
                </div>
                <div v-if="model.status" class="model-status">
                  <StatusTag :status="model.status" />
                </div>
              </div>
            </el-checkbox>
          </div>
        </el-checkbox-group>
      </div>
    </div>
  </SectionPanel>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Select, Close, Check } from '@element-plus/icons-vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import StatusTag from '@/components/common/StatusTag.vue'

interface Model {
  id: string
  name: string
  precision: string
  size: string
  fps: string
  status?: string
}

interface Props {
  models: Model[]
  showBaseline?: boolean
  selectedCount?: number
}

const props = withDefaults(defineProps<Props>(), {
  showBaseline: false,
  selectedCount: 0,
})

const emit = defineEmits<{
  select: [modelId: string, selected: boolean]
  setBaseline: [modelId: string]
}>()

const selectedModels = ref<string[]>([])

const toggleModel = (modelId: string) => {
  const isSelected = selectedModels.value.includes(modelId)
  selectedModels.value = isSelected
    ? selectedModels.value.filter(id => id !== modelId)
    : [...selectedModels.value, modelId]
}

const handleSelect = (modelId: string, selected: boolean) => {
  emit('select', modelId, selected)
}

const selectAll = () => {
  selectedModels.value = props.models.map(model => model.id)
}

const deselectAll = () => {
  selectedModels.value = []
}

const setBaseline = () => {
  if (selectedModels.value.length > 0) {
    emit('setBaseline', selectedModels.value[0])
  }
}

// 监听外部选中的模型
watch(
  () => props.selectedCount,
  () => {
    // 这里可以同步外部状态
  },
  { deep: true }
)
</script>

<style scoped>
.model-selector {
  padding: 4px;
}

.model-selector__actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.model-selector__list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.model-item {
  padding: 16px;
  background: #1b2530;
  border: 1px solid #2c3e50;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s ease;
}

.model-item:hover {
  border-color: #00d4ff;
  background: rgba(0, 212, 255, 0.05);
}

.model-item-selected {
  border-color: #00d4ff;
  background: rgba(0, 212, 255, 0.1);
  box-shadow: 0 0 20px rgba(0, 212, 255, 0.15);
}

.model-item-baseline {
  border-color: #67C23A;
  background: rgba(103, 194, 58, 0.1);
}

.model-checkbox-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.model-info {
  flex: 1;
}

.model-name {
  font-size: 16px;
  font-weight: 600;
  color: #e4e7ed;
  margin-bottom: 4px;
}

.model-subtitle {
  font-size: 13px;
  color: #a8abb2;
  display: flex;
  gap: 12px;
}

.model-precision {
  color: #00d4ff;
  font-weight: 500;
}

.model-size {
  color: #909399;
}

.model-fps {
  color: #909399;
}

.model-status {
  flex-shrink: 0;
}

.model-item:hover .el-checkbox__inner {
  border-color: #00d4ff;
}
</style>