/**
 * ECharts 深色工业科技风主题
 * 背景色 #0f1419，强调色 #00d4ff
 */

export const CHART_THEME = {
  // 背景色
  backgroundColor: '#0f1419',

  // 文本颜色
  textStyle: {
    fontFamily: 'Inter, system-ui, sans-serif',
  },
  title: {
    textStyle: {
      color: '#e4e7ed',
      fontSize: 16,
      fontWeight: 500,
    },
  },

  // 图例
  legend: {
    textStyle: {
      color: '#e4e7ed',
      fontSize: 12,
    },
  },

  // 坐标轴
  categoryAxis: {
    axisLine: {
      lineStyle: {
        color: '#2c3e50',
      },
    },
    axisTick: {
      lineStyle: {
        color: '#2c3e50',
      },
    },
    axisLabel: {
      color: '#a8abb2',
      fontSize: 12,
    },
    splitLine: {
      lineStyle: {
        color: '#1b2530',
      },
    },
  },
  valueAxis: {
    axisLine: {
      lineStyle: {
        color: '#2c3e50',
      },
    },
    axisTick: {
      lineStyle: {
        color: '#2c3e50',
      },
    },
    axisLabel: {
      color: '#a8abb2',
      fontSize: 12,
    },
    splitLine: {
      lineStyle: {
        color: '#1b2530',
      },
    },
  },

  // 工具提示
  tooltip: {
    backgroundColor: 'rgba(15, 20, 25, 0.95)',
    borderColor: '#00d4ff',
    borderWidth: 1,
    textStyle: {
      color: '#e4e7ed',
      fontSize: 13,
    },
    padding: [12, 16],
  },

  // 数据缩放
  dataZoom: {
    borderColor: '#2c3e50',
    textStyle: {
      color: '#a8abb2',
    },
    backgroundColor: '#151c24',
  },
}

// 强调色配置
export const CHART_COLORS = {
  primary: '#00d4ff',
  success: '#67C23A',
  warning: '#E6A23C',
  danger: '#F56C6C',
  info: '#409EFF',

  // 渐变色
  gradients: {
    primary: {
      start: '#00d4ff',
      end: '#0099cc',
    },
    success: {
      start: '#67C23A',
      end: '#4e9628',
    },
    warning: {
      start: '#E6A23C',
      end: '#c47e1e',
    },
    danger: {
      start: '#F56C6C',
      end: '#d44444',
    },
  },

  // 系列色
  series: [
    '#00d4ff',
    '#67C23A',
    '#E6A23C',
    '#F56C6C',
    '#409EFF',
    '#9b59b6',
    '#1abc9c',
    '#34495e',
    '#e74c3c',
  ],
}

// 获取线性渐变配置
export const getLinearGradient = (colorStart: string, colorEnd: string): any => {
  return {
    type: 'linear',
    x: 0,
    y: 0,
    x2: 0,
    y2: 1,
    colorStops: [
      { offset: 0, color: colorStart },
      { offset: 1, color: colorEnd },
    ],
  }
}
