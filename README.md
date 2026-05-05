# AutoTrain 模型工厂系统

面向 YOLO 系列模型的企业级训练全流程管理平台，覆盖数据接入、训练、实验管理、模型导出、Benchmark 的完整链路。

## 系统架构

### 技术栈
- **后端**: FastAPI + SQLAlchemy 2.0 + PostgreSQL + Redis + MinIO + Celery
- **前端**: Vue 3 + TypeScript + Element Plus + ECharts
- **容器化**: Docker + Docker Compose
- **数据库**: PostgreSQL + Redis + MinIO
- **任务调度**: Celery + Redis

### 系统架构图
```
┌─────────────────────────────────────────────────────────────┐
│                    前端层 (Frontend)                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌────────────┐   │
│  │   Vue 3 UI      │  │   Element Plus  │  │  ECharts   │   │
│  └─────────────────┘  └─────────────────┘  └────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    API 网关层 (Gateway)                        │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                    FastAPI                              │ │
│  │ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐      │ │
│  │ │  认证   │ │  项目   │ │  训练   │ │  模型   │      │ │
│  │ └─────────┘ └─────────┘ └─────────┘ └─────────┘      │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    业务服务层 (Services)                       │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐            │
│  │  用户   │ │  数据集  │ │  实验   │ │  模型   │            │
│  │  服务   │ │  服务   │ │  服务   │ │  服务   │            │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘            │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                   任务编排服务 (Orchestrator)             │ │
│  │ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐      │ │
│  │ │  训练   │ │  导出   │ │  监控   │ │  日志   │      │ │
│  │ └─────────┘ └─────────┘ └─────────┘ └─────────┘      │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    数据存储层 (Storage)                       │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐            │
│  │ PostgreSQL │ │  Redis  │ │  MinIO  │ │  日志   │            │
│  │   数据库    │ │  缓存    │ │  文件    │ │  存储    │            │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    资源层 (Resources)                        │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                  GPU/CPU 资源                           │ │
│  │ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐      │ │
│  │ │  GPU 0  │ │  GPU 1  │ │  GPU 2  │ │  GPU 3  │      │ │
│  │ └─────────┘ └─────────┘ └─────────┘ └─────────┘      │ │
│  └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 环境要求
- Docker >= 20.10
- Docker Compose >= 2.0
- CUDA >= 12.0 (GPU加速可选)
- 8GB+ RAM
- 20GB+ 可用磁盘空间

### 1. 克隆项目
```bash
git clone <repository-url>
cd model-factory
```

### 2. 启动系统
```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 初始化数据库
```bash
# 进入后端容器
docker-compose exec backend bash

# 运行数据库迁移
python -c "from app.models.base import engine; from app.models import *; import sqlalchemy; sqlalchemy.MetaData.create_all(engine)"

# 创建管理员用户
python -m app.utils.create_admin
```

### 4. 访问系统
- **前端**: http://localhost:5173
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **数据库管理**: http://localhost:5432 (用户: postgres, 密码: postgres)

## 服务配置

### 环境变量
```bash
# 数据库配置
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=model_factory

# Redis配置
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=

# MinIO配置
MINIO_HOST=minio
MINIO_PORT=9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# JWT配置
JWT_SECRET_KEY=your-secret-key
JWT_EXPIRE_HOURS=24

# API配置
API_HOST=0.0.0.0
API_PORT=8000
```

### 网络配置
```yaml
# core-net: 核心服务网络
networks:
  core-net:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16

# job-net: 任务执行网络
  job-net:
    driver: bridge
    ipam:
      config:
        - subnet: 172.21.0.0/16
```

### 卷配置
```yaml
volumes:
  postgres-data:
    driver: local
  redis-data:
    driver: local
  minio-data:
    driver: local
```

## 系统功能

### 1. 项目管理
- 项目创建和编辑
- 项目状态管理
- 团队协作
- 项目统计

### 2. 数据集管理
- 数据集上传和导入
- 数据标注支持
- 数据质量检查
- 数据集版本管理

### 3. 训练计划
- 训练参数配置
- 超参数优化
- 训练策略选择
- 资源调度

### 4. 实验管理
- 实验创建和管理
- 实验监控
- 实验日志查看
- 实验结果分析

### 5. 模型管理
- 模型训练
- 模型评估
- 模型注册
- 模型导出

### 6. 分析与决策
- 实验对比分析
- 模型评分系统
- 训练报告生成
- 数据可视化

## 使用指南

### 1. 创建项目
1. 登录系统
2. 点击"新建项目"
3. 填写项目信息
4. 选择项目类型
5. 保存项目

### 2. 上传数据集
1. 进入项目详情页
2. 点击"数据集管理"
3. 点击"上传数据集"
4. 选择数据文件
5. 配置数据格式
6. 开始上传

### 3. 创建训练计划
1. 进入项目详情页
2. 点击"训练计划"
3. 点击"新建计划"
4. 选择基础模型
5. 配置训练参数
6. 设置优化策略
7. 保存计划

### 4. 运行实验
1. 进入训练计划详情
2. 点击"创建实验"
3. 配置实验参数
4. 选择GPU资源
5. 启动实验

### 5. 查看结果
1. 进入实验详情页
2. 查看训练指标
3. 查看实验日志
4. 分析实验结果
5. 导出实验报告

## API文档

### 认证接口
- `POST /api/v1/auth/login` - 用户登录
- `POST /api/v1/auth/register` - 用户注册
- `GET /api/v1/auth/me` - 获取当前用户信息

### 项目接口
- `GET /api/v1/projects` - 获取项目列表
- `POST /api/v1/projects` - 创建项目
- `GET /api/v1/projects/{id}` - 获取项目详情
- `PUT /api/v1/projects/{id}` - 更新项目
- `DELETE /api/v1/projects/{id}` - 删除项目

### 数据集接口
- `GET /api/v1/datasets` - 获取数据集列表
- `POST /api/v1/datasets` - 上传数据集
- `GET /api/v1/datasets/{id}` - 获取数据集详情
- `PUT /api/v1/datasets/{id}` - 更新数据集
- `DELETE /api/v1/datasets/{id}` - 删除数据集

### 训练计划接口
- `GET /api/v1/training-plans` - 获取训练计划列表
- `POST /api/v1/training-plans` - 创建训练计划
- `GET /api/v1/training-plans/{id}` - 获取训练计划详情
- `POST /api/v1/training-plans/{id}/start` - 启动训练计划
- `POST /api/v1/training-plans/{id}/stop` - 停止训练计划

### 实验接口
- `GET /api/v1/experiments` - 获取实验列表
- `POST /api/v1/experiments` - 创建实验
- `GET /api/v1/experiments/{id}` - 获取实验详情
- `POST /api/v1/experiments/{id}/start` - 启动实验
- `POST /api/v1/experiments/{id}/stop` - 停止实验
- `GET /api/v1/experiments/{id}/logs` - 获取实验日志
- `GET /api/v1/experiments/{id}/metrics` - 获取实验指标

### 模型接口
- `GET /api/v1/models` - 获取模型列表
- `POST /api/v1/models` - 注册模型
- `GET /api/v1/models/{id}` - 获取模型详情
- `PUT /api/v1/models/{id}` - 更新模型
- `DELETE /api/v1/models/{id}` - 删除模型

### 报告接口
- `GET /api/v1/reports` - 获取报告列表
- `POST /api/v1/reports` - 生成报告
- `GET /api/v1/reports/{id}` - 获取报告详情
- `GET /api/v1/reports/{id}/download` - 下载报告

## 故障排除

### 常见问题

1. **服务启动失败**
   ```bash
   # 检查端口占用
   netstat -tlnp | grep :8000
   netstat -tlnp | grep :5432
   netstat -tlnp | grep :6379
   
   # 检查Docker网络
   docker network ls
   docker network inspect model-factory_core-net
   ```

2. **数据库连接失败**
   ```bash
   # 检查PostgreSQL状态
   docker-compose logs postgres
   
   # 重置数据库
   docker-compose down
   docker volume rm model-factory_postgres-data
   docker-compose up -d
   ```

3. **Redis连接失败**
   ```bash
   # 检查Redis状态
   docker-compose logs redis
   
   # 重置Redis
   docker-compose down
   docker volume rm model-factory_redis-data
   docker-compose up -d
   ```

4. **MinIO访问失败**
   ```bash
   # 检查MinIO状态
   docker-compose logs minio
   
   # 访问MinIO控制台
   http://localhost:9000
   用户名: minioadmin
   密码: minioadmin
   ```

5. **GPU访问失败**
   ```bash
   # 检查GPU设备
   docker-compose exec backend nvidia-smi
   
   # 检查容器GPU支持
   docker-compose exec backend python -c "import torch; print(torch.cuda.is_available())"
   ```

### 日志查看
```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f worker
docker-compose logs -f frontend

# 实时日志监控
docker-compose logs -f --tail=100 backend
```

## 性能优化

### 数据库优化
- 创建适当的索引
- 定期清理过期数据
- 使用连接池

### 缓存优化
- Redis缓存热点数据
- 实现多层缓存策略
- 设置合理的缓存过期时间

### 文件存储优化
- 使用MinIO对象存储
- 实现文件分片上传
- 压缩大文件

### GPU资源优化
- 任务调度优化
- GPU资源隔离
- 批量处理任务

## 安全配置

### 数据库安全
- 使用强密码
- 限制数据库访问
- 定期备份数据

### API安全
- JWT令牌认证
- API访问限制
- 输入数据验证

### 文件安全
- 文件类型验证
- 文件大小限制
- 恶意文件检测

### 网络安全
- 使用HTTPS
- 防火墙配置
- 网络隔离

## 扩展开发

### 添加新的模型类型
1. 扩展数据库模型
2. 添加API接口
3. 实现训练任务
4. 更新前端界面

### 添加新的数据处理功能
1. 扩展数据集处理器
2. 添加数据验证逻辑
3. 实现数据转换器
4. 更新配置文件

### 添加新的评估指标
1. 扩展评估模型
2. 添加指标计算逻辑
3. 实现指标可视化
4. 更新报告生成

## 部署指南

### 生产环境部署
```bash
# 1. 配置环境变量
cp .env.example .env
vim .env

# 2. 构建生产镜像
docker-compose -f docker-compose.prod.yml build

# 3. 启动服务
docker-compose -f docker-compose.prod.yml up -d

# 4. 初始化数据库
docker-compose -f docker-compose.prod.yml exec backend python -m app.utils.init_db

# 5. 配置反向代理
nginx -t
nginx -s reload
```

### 监控配置
```bash
# 1. 配置Prometheus
docker-compose -f docker-compose.prod.yml exec prometheus prometheus

# 2. 配置Grafana
docker-compose -f docker-compose.prod.yml exec grafana grafana-cli plugins install grafana-clock

# 3. 配置日志收集
docker-compose -f docker-compose.prod.yml exec fluentd fluentd -c /fluentd/etc/fluent.conf
```

### 备份策略
```bash
# 1. 数据库备份
docker-compose exec postgres pg_dump -U postgres model_factory > backup.sql

# 2. 文件备份
docker-compose exec minio mc cp minio/model-factory /backup/

# 3. 配置备份
tar -czf config-backup.tar.gz .env docker-compose.yml
```

## 许可证

MIT License

## 联系方式

- 项目维护者: [Your Name]
- 邮箱: [your.email@example.com]
- 项目地址: [GitHub Repository URL]
- 问题反馈: [GitHub Issues URL]

## 更新日志

### v1.0.0 (2024-01-15)
- 初始版本发布
- 完整的前后端实现
- 容器化部署
- 基础功能完整