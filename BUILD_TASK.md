# AutoTrain 模型工厂系统 — 构建任务书

## 当前状态
项目已有骨架代码在 /home/master/model-factory，包括：
- 后端：FastAPI + SQLAlchemy + PostgreSQL，已有 models（Project, Dataset, DatasetVersion, Experiment, TrainJob, Model, User, AuditLog, AgentRun, ProgramMd, ResultsTsv），但 API 只有 auth + projects
- 前端：Vue 3 + Element Plus + ECharts + Pinia，但只有 placeholder 页面
- Docker Compose：PostgreSQL + Redis + Backend + Frontend
- 文档：ARCHITECTURE.md, PRD.md, DEVELOPMENT-PLAN.md, SCHEDULE.md

## 你的任务：完成整个系统的构建

### 第一优先级：后端 API 补全（必须完成）
需要为以下模型添加完整的 CRUD API（路由、schema、service、repository）：
1. Datasets（含版本管理、上传、质检触发）
2. Experiments（含状态机：pending→running→completed/failed/discarded）
3. TrainJobs（含状态机：queued→running→completed/failed/cancelled）
4. Models（模型注册、版本管理、状态变更）

修复 projects.py 中的 bug：多处用了大写的 `Project.xxx` 而非小写的 `project.xxx`

### 第二优先级：任务编排服务
添加 Celery worker 配置和任务：
1. train_task：提交训练任务（调用 ultralytics 容器）
2. export_task：模型导出（ONNX/TensorRT）
3. quality_check_task：数据集质检

### 第三优先级：前端管理台（企业级高保真 UI）

#### 设计约束（来自 ui-ux-pro-max + frontend-design skills）：

**风格定位**：深色科技感工业风（Dark Industrial Tech）
- 主色调：深邃的暗蓝灰（#0f1419）背景 + 亮青蓝（#00d4ff）强调色
- 辅助色：暗绿（成功）、琥珀（警告）、玫红（错误）
- 字体：DM Sans（UI）+ JetBrains Mono（数据/代码）
- 圆角：4px（紧凑工业感）
- 阴影：深色内嵌式（inset shadow > drop shadow）
- 动效：克制，仅用于状态转换和数据加载

**布局规范**：
- 左侧固定侧边栏（220px，可折叠至 64px）
- 顶部导航栏（48px，项目选择器 + 用户信息）
- 主内容区带面包屑
- 密度：中高密度，表格行高 48px，卡片间距 16px

**必须实现的页面**：
1. **仪表盘 Dashboard**：GPU 监控、活跃项目数、近期训练任务、系统状态
2. **项目列表**：卡片/列表视图切换、搜索、筛选、新建
3. **项目详情**：Tab 式（概览、数据集、实验、模型、设置）
4. **数据集管理**：上传、版本列表、质检报告、类别分布图
5. **实验列表**：状态筛选、指标对比表格、sparkline 趋势图
6. **实验详情**：训练配置、指标曲线、日志、资源使用
7. **模型仓库**：模型卡片、版本历史、状态标签、导出操作
8. **训练监控**：实时 GPU 使用率、任务队列、Worker 状态
9. **系统设置**：基础模型配置、Worker 配置、用户管理

**组件要求**：
- 状态标签（StatusTag）：不同状态不同颜色，带 pulse 动画表示进行中
- 指标卡片（MetricCard）：大数字 + 趋势箭头 + 小标签
- 数据表格（DataTable）：排序、筛选、分页、行选择
- 步骤表单（StepForm）：创建实验/训练计划的向导式表单
- 日志查看器（LogViewer）：带自动滚动和搜索的终端风格日志
- 图表（ECharts）：训练曲线、类别分布、资源使用

**Mock 数据**：前端需要完整的 mock service，使得不依赖后端也能运行和演示主流程

#### 前端工程结构要求：
```
frontend/src/
├── api/           # API 客户端层
├── assets/        # 静态资源
│   └── styles/
│       ├── variables.scss    # 设计 token
│       ├── global.scss       # 全局样式
│       └── dark-theme.scss   # 深色主题
├── components/    # 可复用组件
│   ├── layout/    # 布局组件
│   ├── common/    # 通用组件
│   └── charts/    # 图表组件
├── composables/   # Vue composables
├── mock/          # Mock 数据和服务
├── router/        # 路由
├── stores/        # Pinia stores
├── types/         # TypeScript 类型
├── utils/         # 工具函数
└── views/         # 页面
    ├── dashboard/
    ├── projects/
    ├── datasets/
    ├── experiments/
    ├── models/
    ├── training/
    └── settings/
```

### 第四优先级：Docker 部署
确保所有服务可以通过 docker-compose up 一键启动

## 关键原则
1. 代码质量 > 功能数量。宁可少做几个页面，也要确保已有页面完整可用
2. 前端必须使用 mock 数据，不依赖后端也能独立运行
3. 后端 API 必须有完整的类型注解和错误处理
4. 状态机必须严格，不允许非法状态转换
5. 所有配置通过环境变量管理

## 执行方式
从后端开始，逐模块完成，然后做前端。每完成一个模块就确保能运行。
