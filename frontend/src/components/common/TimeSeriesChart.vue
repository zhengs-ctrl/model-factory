<template>
  <div ref="chartRef" class="time-series-chart"></div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { PropType } from 'vue'
import * as echarts from 'echarts'
import { CHART_COLORS, CHART_THEME, getLinearGradient } from '@/charts/theme'
import { formatBytes } from '@/utils/format'

interface ChartSeries {
  name: string
  data: Array<number | null>
  color?: string
  area?: boolean
}

const props = defineProps({
  labels: {
    type: Array as PropType<string[]>,
    default: () => [],
  },
  series: {
    type: Array as PropType<ChartSeries[]>,
    default: () => [],
  },
  valueType: {
    type: String as PropType<'percent' | 'bytes' | 'number'>,
    default: 'number',
  },
  precision: {
    type: Number,
    default: 1,
  },
  min: {
    type: Number,
    default: undefined,
  },
  max: {
    type: Number,
    default: undefined,
  },
})

const chartRef = ref<HTMLElement>()
let chartInstance: echarts.ECharts | null = null
let resizeObserver: ResizeObserver | null = null

const formatValue = (value: number | null | undefined) => {
  if (value === null || value === undefined || Number.isNaN(value)) return '-'
  if (props.valueType === 'bytes') return `${formatBytes(value)}/s`
  if (props.valueType === 'percent') return `${value.toFixed(0)}%`
  return value.toFixed(props.precision)
}

const getOption = (): echarts.EChartsOption => {
  const hasSeries = props.series.some((item) => item.data.some((value) => value !== null && value !== undefined))
  return {
    backgroundColor: 'transparent',
    animationDuration: 300,
    textStyle: CHART_THEME.textStyle,
    grid: {
      left: 16,
      right: 16,
      top: 20,
      bottom: 28,
      containLabel: true,
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: CHART_THEME.tooltip.backgroundColor,
      borderColor: CHART_THEME.tooltip.borderColor,
      borderWidth: CHART_THEME.tooltip.borderWidth,
      textStyle: CHART_THEME.tooltip.textStyle,
      padding: CHART_THEME.tooltip.padding,
      valueFormatter: (value) => formatValue(Number(value)),
    },
    legend: {
      top: 0,
      right: 0,
      textStyle: CHART_THEME.legend.textStyle,
      itemWidth: 10,
      itemHeight: 10,
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: props.labels,
      axisLine: CHART_THEME.categoryAxis.axisLine,
      axisTick: CHART_THEME.categoryAxis.axisTick,
      axisLabel: {
        ...CHART_THEME.categoryAxis.axisLabel,
        formatter: (value: string) => value.slice(-8),
      },
    },
    yAxis: {
      type: 'value',
      min: props.min,
      max: props.max,
      axisLine: CHART_THEME.valueAxis.axisLine,
      axisTick: CHART_THEME.valueAxis.axisTick,
      axisLabel: {
        ...CHART_THEME.valueAxis.axisLabel,
        formatter: (value: number) => formatValue(value),
      },
      splitLine: CHART_THEME.valueAxis.splitLine,
    },
    series: props.series.map((item, index) => {
      const color = item.color || CHART_COLORS.series[index % CHART_COLORS.series.length]
      return {
        type: 'line',
        name: item.name,
        data: item.data,
        smooth: true,
        showSymbol: false,
        connectNulls: false,
        lineStyle: {
          width: 2,
          color,
        },
        areaStyle: item.area ? {
          color: getLinearGradient(`${color}99`, `${color}00`),
        } : undefined,
      }
    }),
    graphic: hasSeries ? [] : [{
      type: 'text',
      left: 'center',
      top: 'middle',
      style: {
        text: '等待监控数据',
        fill: '#94a3b8',
        fontSize: 14,
        fontFamily: CHART_THEME.textStyle.fontFamily,
      },
    }],
  }
}

const initChart = () => {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  chartInstance.setOption(getOption())
  resizeObserver = new ResizeObserver(() => chartInstance?.resize())
  resizeObserver.observe(chartRef.value)
}

const updateChart = () => {
  chartInstance?.setOption(getOption(), true)
}

watch(() => [props.labels, props.series, props.valueType, props.min, props.max], updateChart, { deep: true })

onMounted(() => {
  initChart()
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  chartInstance?.dispose()
  chartInstance = null
})
</script>

<style scoped>
.time-series-chart {
  width: 100%;
  min-height: 280px;
}
</style>
