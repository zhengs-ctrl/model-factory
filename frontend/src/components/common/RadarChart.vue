<template>
  <div class="radar-chart" ref="chartRef"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, PropType } from 'vue'
import * as echarts from 'echarts'
import { CHART_THEME, CHART_COLORS, getLinearGradient } from '@/charts/theme'

interface RadarData {
  name: string
  value: number[]
  max?: number
  lineStyle?: any
  areaStyle?: any
}

interface Props {
  data: RadarData[]
  legend?: string[]
  loading?: boolean
  size?: 'small' | 'medium' | 'large'
  unit?: string
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  size: 'medium',
  legend: () => [],
})

const chartRef = ref<HTMLElement>()
let chartInstance: any = null
let resizeObserver: ResizeObserver | null = null

const getOption = () => {
  const indicatorNames = props.data.length > 0 ? props.data[0].value.map((_, i) => ({
    name: props.legend[i] || `指标${i + 1}`,
    max: 100,
  })) : []

  return {
    backgroundColor: CHART_THEME.backgroundColor,
    title: {
      show: false,
    },
    tooltip: {
      trigger: 'item',
      backgroundColor: CHART_THEME.tooltip.backgroundColor,
      borderColor: CHART_THEME.tooltip.borderColor,
      borderWidth: CHART_THEME.tooltip.borderWidth,
      textStyle: CHART_THEME.tooltip.textStyle,
      padding: CHART_THEME.tooltip.padding,
      formatter: (params: any) => {
        const data = params.data
        return `
          <div style="padding: 4px 8px;">
            <div style="font-weight: 600; margin-bottom: 4px; color: #e4e7ed;">
              ${params.seriesName}
            </div>
            ${indicatorNames.map((indicator, i) => `
              <div style="font-size: 12px; margin: 2px 0;">
                ${indicator.name}: ${data.value[i]}${props.unit || ''}
              </div>
            `).join('')}
          </div>
        `
      },
    },
    radar: {
      indicator: indicatorNames,
      radius: getRadius(),
      shape: 'polygon',
      splitNumber: 5,
      axisLine: {
        lineStyle: {
          color: CHART_THEME.categoryAxis.splitLine.lineStyle.color,
        },
      },
      splitLine: {
        lineStyle: {
          color: CHART_THEME.categoryAxis.splitLine.lineStyle.color,
        },
      },
      splitArea: {
        areaStyle: {
          color: ['rgba(15, 20, 25, 0.2)', 'rgba(21, 28, 36, 0.4)'],
        },
      },
      name: {
        textStyle: {
          color: CHART_THEME.categoryAxis.axisLabel.color,
          fontSize: 12,
        },
      },
    },
    legend: {
      data: props.data.map(d => d.name),
      orient: 'horizontal',
      bottom: 10,
      textStyle: {
        color: CHART_THEME.legend.textStyle.color,
        fontSize: 12,
      },
      itemWidth: 8,
      itemHeight: 8,
    },
    series: props.data.map((item, index) => ({
      type: 'radar',
      name: item.name,
      data: [item.value],
      lineStyle: item.lineStyle || {
        width: 2,
        color: CHART_COLORS.series[index % CHART_COLORS.series.length],
      },
      areaStyle: item.areaStyle || {
        opacity: 0.2,
        color: CHART_COLORS.series[index % CHART_COLORS.series.length],
      },
      symbol: 'circle',
      symbolSize: 6,
      emphasis: {
        lineStyle: {
          width: 3,
        },
        areaStyle: {
          opacity: 0.4,
        },
      },
    })),
  }
}

const getRadius = () => {
  if (props.size === 'small') return '50%'
  if (props.size === 'large') return '75%'
  return '65%'
}

const initChart = () => {
  if (!chartRef.value) return

  chartInstance = echarts.init(chartRef.value)
  chartInstance.setOption(getOption())

  // 响应式调整
  resizeObserver = new ResizeObserver(() => {
    chartInstance.resize()
  })
  resizeObserver.observe(chartRef.value)
}

const updateChart = () => {
  if (chartInstance) {
    chartInstance.setOption(getOption())
  }
}

// 监听数据变化
watch([() => props.data, () => props.legend, () => props.size], updateChart)

onMounted(() => {
  initChart()
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  if (chartInstance) {
    chartInstance.dispose()
  }
})
</script>

<style scoped>
.radar-chart {
  width: 100%;
  height: 100%;
  min-height: 300px;
  border-radius: 8px;
}

.radar-chart.small {
  min-height: 200px;
}

.radar-chart.medium {
  min-height: 300px;
}

.radar-chart.large {
  min-height: 400px;
}
</style>
