import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import './styles/global.scss'

import App from './App.vue'
import router from './router'

const app = createApp(App)

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 使用插件
app.use(createPinia())
app.use(router)
app.use(ElementPlus, {
  size: 'default',
  zIndex: 2000,
})

// 全局配置
const globalConfig = {
  message: {
    max: 3,
  },
}

app.config.globalProperties.$ELEMENT = globalConfig

// 全局错误处理
app.config.errorHandler = (err, vm, info) => {
  console.error('Vue Error:', err)
  console.error('Error Info:', info)
  console.error('Component:', vm?.$options?.name)
}

// 全局警告处理
app.config.warnHandler = (msg, vm, trace) => {
  console.warn('Vue Warning:', msg)
  console.warn('Trace:', trace)
}

// 严格模式（开发环境启用）
if (import.meta.env.DEV) {
  app.config.devtools = true
  app.config.performance = true
}

// 挂载应用
app.mount('#app')
