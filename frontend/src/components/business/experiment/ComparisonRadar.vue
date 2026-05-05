<template>
  <SectionPanel title="模型对比雷达图">
    <div class="comparison-radar">
      <div class="radar-container">
        <RadarChart
          :data="radarData"
          :legend="legendData"
          :size="'large'"
          :loading="loading"
        />
      </div>
    </div>
  </SectionPanel>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import SectionPanel from '@/components/common/SectionPanel.vue'
import RadarChart from '@/components/common/RadarChart.vue'

interface ModelData {
  id: string
  name: string
  values: number[]
  color: string
}

interface Props {
  selectedModels: string[]
  modelData: ModelData[]
  loading?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
})

const legendData = computed(() => {
  return props.modelData.map(item => item.name)
})

const radarData = computed(() => {
  return props.modelData.map(model => ({
    name: model.name,
    value: model.values,
    lineStyle: {
      width: 2,
      color: model.color,
    },
    areaStyle: {
      opacity: 0.2,
      color: model.color,
    },
  }))
})
</script>

<style scoped>
.comparison-radar {
  padding: 4px;
}

.radar-container {
  height: 400px;
}
</style>