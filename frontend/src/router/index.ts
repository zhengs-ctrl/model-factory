import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: Array<RouteRecordRaw> = [
  {
    path: '/',
    name: 'Workspace',
    component: () => import('@/views/workspace/WorkspaceView.vue'),
    meta: {
      title: '工作台',
      requiresAuth: true
    }
  },
  {
    path: '/workspace',
    redirect: '/'
  },
  {
    path: '/projects',
    name: 'Projects',
    component: () => import('@/views/project/ProjectListView.vue'),
    meta: {
      title: '项目管理',
      requiresAuth: true
    }
  },
  {
    path: '/projects/:projectId',
    component: () => import('@/views/project/ProjectWorkspaceLayout.vue'),
    meta: {
      title: '项目空间',
      requiresAuth: true
    },
    children: [
      {
        path: '',
        redirect: { name: 'ProjectOverview' }
      },
      {
        path: 'overview',
        name: 'ProjectOverview',
        component: () => import('@/views/project/ProjectDetailView.vue'),
        meta: {
          title: '项目概览',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '概览',
          workspaceSection: 'overview'
        }
      },
      {
        path: 'data',
        redirect: (to) => ({
          path: '/datasets',
          query: { project_id: String(to.params.projectId) },
        }),
      },
      {
        path: 'training',
        redirect: (to) => ({
          path: '/training',
          query: { project_id: String(to.params.projectId) },
        }),
      },
      {
        path: 'training/:id',
        redirect: (to) => ({
          path: '/training',
          query: { project_id: String(to.params.projectId), plan_id: String(to.params.id) },
        }),
      },
      {
        path: 'evaluations',
        name: 'ProjectEvaluations',
        component: () => import('@/views/testing/ModelTestingCenterView.vue'),
        meta: {
          title: '项目评估',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '评估',
          workspaceSection: 'evaluations'
        }
      },
      {
        path: 'models',
        name: 'ProjectModels',
        component: () => import('@/views/model/ModelsCenterView.vue'),
        meta: {
          title: '项目模型',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '模型',
          workspaceSection: 'models'
        }
      },
      {
        path: 'reports',
        name: 'ProjectReports',
        component: () => import('@/views/analysis/TrainingReportView.vue'),
        meta: {
          title: '训练报告',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '评估',
          workspaceSection: 'reports'
        }
      },
      {
        path: 'deployments',
        name: 'ProjectDeployments',
        component: () => import('@/views/project/ProjectWorkspacePlaceholderView.vue'),
        meta: {
          title: '项目部署',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '部署',
          workspaceSection: 'deployments',
          workspaceTitle: '部署中心',
          workspaceDescription: '部署域将在项目空间内承接模型版本发布、实例管理、回滚和运行状态监控。'
        }
      },
      {
        path: 'applications',
        name: 'ProjectApplications',
        component: () => import('@/views/project/ProjectWorkspacePlaceholderView.vue'),
        meta: {
          title: '项目应用',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '应用',
          workspaceSection: 'applications',
          workspaceTitle: '应用中心',
          workspaceDescription: '应用域将在项目空间内承接多模型编排、输入输出、规则链路和业务流程联动。'
        }
      },
      {
        path: 'monitoring',
        name: 'ProjectMonitoring',
        component: () => import('@/views/project/ProjectWorkspacePlaceholderView.vue'),
        meta: {
          title: '项目监控',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '监控',
          workspaceSection: 'monitoring',
          workspaceTitle: '监控运维',
          workspaceDescription: '这里将收敛训练、评估、部署和应用日志，并提供项目级告警和审计时间线。'
        }
      },
      {
        path: 'settings',
        name: 'ProjectSettings',
        component: () => import('@/views/project/ProjectWorkspacePlaceholderView.vue'),
        meta: {
          title: '项目设置',
          requiresAuth: true,
          navGroup: '项目空间',
          navStage: '设置',
          workspaceSection: 'settings',
          workspaceTitle: '项目设置',
          workspaceDescription: '这里将管理项目编码、负责人、默认算法框架、默认资源配置和项目级策略。'
        }
      },
    ]
  },
  {
    path: '/datasets',
    name: 'Datasets',
    component: () => import('@/views/dataset/DatasetListView.vue'),
    meta: {
      title: '数据集管理',
      requiresAuth: true
    }
  },
  {
    path: '/datasets/annotations',
    name: 'DatasetAnnotations',
    component: () => import('@/views/dataset/DatasetAnnotationView.vue'),
    meta: {
      title: '标注可视化',
      requiresAuth: true
    }
  },
  {
    path: '/training',
    name: 'Training',
    component: () => import('@/views/training/TrainingListView.vue'),
    meta: {
      title: '训练中心',
      requiresAuth: true
    }
  },
  {
    path: '/training/:id',
    redirect: (to) => ({
      path: '/training',
      query: { plan_id: String(to.params.id) },
    }),
  },
  {
    path: '/model-testing',
    name: 'ModelTesting',
    component: () => import('@/views/testing/ModelTestingCenterView.vue'),
    meta: {
      title: '模型测试',
      requiresAuth: true
    }
  },
  {
    path: '/models',
    name: 'ModelsCenter',
    component: () => import('@/views/model/ModelsCenterView.vue'),
    meta: {
      title: '模型中心',
      requiresAuth: true
    }
  },
  {
    path: '/analysis',
    name: 'Analysis',
    redirect: (to) => ({
      path: '/model-testing',
      query: {
        ...to.query,
        tab: 'comparison',
      },
    })
  },
  {
    path: '/analysis/experiment-comparison',
    name: 'ExperimentComparison',
    redirect: (to) => ({
      path: '/model-testing',
      query: {
        ...to.query,
        tab: 'comparison',
      },
    }),
    meta: {
      title: '任务实验对比',
      requiresAuth: true
    }
  },
  {
    path: '/analysis/model-scoring',
    name: 'ModelScoring',
    redirect: (to) => ({
      path: '/model-testing',
      query: {
        ...to.query,
        tab: 'scoring',
      },
    }),
    meta: {
      title: '项目模型评分',
      requiresAuth: true
    }
  },
  {
    path: '/analysis/training-report',
    name: 'TrainingReport',
    component: () => import('@/views/analysis/TrainingReportView.vue'),
    meta: {
      title: '任务训练报告',
      requiresAuth: true
    }
  },
  {
    path: '/analysis/model-registration',
    name: 'ModelRegistration',
    redirect: (to) => ({
      path: '/models',
      query: {
        ...to.query,
        tab: 'registration',
      },
    }),
    meta: {
      title: '模型注册',
      requiresAuth: true
    }
  },
  {
    path: '/analysis/model-detail',
    name: 'ModelDetail',
    redirect: (to) => ({
      path: '/models',
      query: {
        ...to.query,
        tab: 'library',
        ...(typeof to.query.id === 'string' ? { model_id: to.query.id } : {}),
      },
    }),
    meta: {
      title: '模型流转详情',
      requiresAuth: true
    }
  },
  {
    path: '/releases',
    name: 'Releases',
    redirect: (to) => ({
      path: '/models',
      query: {
        ...to.query,
        tab: 'approval',
      },
    })
  },
  {
    path: '/releases/approval',
    name: 'ModelApproval',
    redirect: (to) => ({
      path: '/models',
      query: {
        ...to.query,
        tab: 'approval',
      },
    }),
    meta: {
      title: '模型审批',
      requiresAuth: true
    }
  },
  {
    path: '/system',
    name: 'SystemSettings',
    component: () => import('@/views/system/SystemSettingsView.vue'),
    meta: {
      title: '系统设置',
      requiresAuth: true,
      adminOnly: true
    }
  },
  {
    path: '/system/monitoring',
    name: 'SystemMonitoring',
    component: () => import('@/views/system/SystemMonitoringView.vue'),
    meta: {
      title: '资源监控',
      requiresAuth: true,
      adminOnly: true
    }
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: {
      title: '登录',
      requiresAuth: false
    }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/workspace/WorkspaceView.vue'),
    meta: {
      title: '页面未找到'
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 全局路由守卫
router.beforeEach((to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title ? `${to.meta.title} - AutoTrain 模型工厂` : 'AutoTrain 模型工厂'
  
  // 检查认证状态
  const requiresAuth = to.meta.requiresAuth !== false
  const adminOnly = to.meta.adminOnly === true
  
  const token = localStorage.getItem('auth_token')
  const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}')
  
  if (requiresAuth && !token) {
    // 需要认证但没有登录，重定向到登录页
    next({ name: 'Login', query: { redirect: to.fullPath } })
    return
  }
  
  if (adminOnly && currentUser.role !== 'admin') {
    // 需要管理员权限但用户不是管理员
    next({ name: 'Workspace' })
    return
  }
  
  next()
})

export default router
