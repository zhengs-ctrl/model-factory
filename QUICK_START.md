# AutoTrain 模型工厂系统 - 快速启动指南

## 🚀 5分钟快速启动

### 前置条件
- Docker >= 20.10
- Docker Compose >= 2.0
- 8GB+ 可用内存
- 20GB+ 可用磁盘空间

### 一键启动
```bash
# 1. 进入项目目录
cd /home/master/model-factory

# 2. 启动所有服务
docker-compose up -d

# 3. 查看服务状态
docker-compose ps

# 4. 查看日志
docker-compose logs -f
```

### 访问系统
- **前端界面**: http://localhost:5173
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **MinIO控制台**: http://localhost:9000 (minioadmin/minioadmin)

---

## 📋 详细启动步骤

### Step 1: 环境检查
```bash
# 检查Docker版本
docker --version
docker-compose --version

# 检查可用资源
docker system df
free -h
df -h
```

### Step 2: 配置环境变量
```bash
# 复制环境变量配置
cp .env.example .env

# 编辑环境变量（可选）
vim .env
```

### Step 3: 启动服务
```bash
# 启动所有服务
docker-compose up -d

# 等待服务启动（约30-60秒）
docker-compose ps

# 检查服务状态
docker-compose ps
```

### Step 4: 初始化数据库
```bash
# 进入后端容器
docker-compose exec backend bash

# 创建数据库表
python -c "from app.models.base import engine; from app.models import *; import sqlalchemy; sqlalchemy.MetaData.create_all(engine)"

# 创建管理员用户
python -m app.utils.create_admin

# 退出容器
exit
```

### Step 5: 验证服务
```bash
# 验证后端API
curl http://localhost:8000/api/v1/health

# 验证前端
curl http://localhost:5173

# 验证数据库
docker-compose exec postgres psql -U postgres -d model_factory -c "\dt"

# 验证Redis
docker-compose exec redis redis-cli ping

# 验证MinIO
curl http://localhost:9000/minio/health/live
```

---

## ✅ 功能验证清单

### 1. 用户认证验证
```bash
# 注册新用户
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"password123","email":"test@example.com"}'

# 登录获取token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"password123"}'

# 获取当前用户信息
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 2. 项目管理验证
```bash
# 创建项目
curl -X POST http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"测试项目","description":"这是一个测试项目","task_type":"detection","status":"active"}'

# 获取项目列表
curl http://localhost:8000/api/v1/projects \
  -H "Authorization: Bearer YOUR_TOKEN"

# 获取项目详情
curl http://localhost:8000/api/v1/projects/1 \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 3. 数据集管理验证
```bash
# 创建数据集
curl -X POST http://localhost:8000/api/v1/datasets \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"测试数据集","project_id":1,"data_type":"image","label_format":"yolo"}'

# 获取数据集列表
curl http://localhost:8000/api/v1/datasets \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### 4. 训练计划验证
```bash
# 创建训练计划
curl -X POST http://localhost:8000/api/v1/training-plans \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"project_id":1,"name":"测试训练计划","dataset_version_id":1,"base_model_id":1}'

# 启动训练计划
curl -X POST http://localhost:8000/api/v1/training-plans/1/start \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 🎯 前端功能验证

### 1. 登录界面
1. 打开浏览器访问 http://localhost:5173
2. 点击"登录"按钮
3. 输入用户名和密码
4. 验证登录成功

### 2. 工作台界面
1. 登录后进入工作台
2. 验证统计卡片显示正确
3. 验证快速导航功能正常
4. 验证系统状态显示正常

### 3. 项目管理
1. 点击"项目管理"
2. 验证项目列表显示
3. 创建新项目
4. 编辑项目信息
5. 删除项目

### 4. 数据集管理
1. 点击"数据集管理"
2. 验证数据集列表显示
3. 上传数据集（测试数据）
4. 验证数据集信息

### 5. 训练管理
1. 点击"训练管理"
2. 验证训练任务列表
3. 创建训练计划
4. 启动训练任务
5. 查看训练日志

### 6. 分析与决策
1. 点击"实验对比"
2. 验证对比图表显示
3. 点击"模型评分"
4. 验证评分数据
5. 点击"训练报告"
6. 验证报告生成

---

## 🔍 故障排查

### 常见问题解决

#### 1. 端口冲突
```bash
# 检查端口占用
netstat -tlnp | grep -E ':(5173|8000|5432|6379|9000)'

# 修改端口（编辑.env文件）
vim .env

# 重启服务
docker-compose down
docker-compose up -d
```

#### 2. 服务启动失败
```bash
# 查看详细日志
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres

# 检查容器状态
docker-compose ps

# 重启失败的服务
docker-compose restart backend
```

#### 3. 数据库连接失败
```bash
# 检查PostgreSQL状态
docker-compose logs postgres

# 重置数据库（警告：会删除数据）
docker-compose down
docker volume rm model-factory_postgres-data
docker-compose up -d
```

#### 4. 前端无法访问
```bash
# 检查前端容器状态
docker-compose logs frontend

# 重新构建前端镜像
docker-compose build frontend
docker-compose up -d frontend
```

#### 5. GPU无法使用
```bash
# 检查nvidia-docker支持
docker run --rm --gpus all nvidia/cuda:12.0-base nvidia-smi

# 检查容器内GPU
docker-compose exec backend nvidia-smi

# 检查PyTorch GPU支持
docker-compose exec backend python -c "import torch; print(torch.cuda.is_available())"
```

---

## 📊 性能监控

### 系统监控
```bash
# 查看容器资源使用
docker stats

# 查看磁盘使用
docker system df

# 查看网络流量
docker network inspect model-factory_core-net
```

### 应用监控
```bash
# 查看API响应时间
time curl http://localhost:8000/api/v1/health

# 查看数据库查询
docker-compose exec postgres psql -U postgres -d model_factory -c "SELECT * FROM pg_stat_activity;"

# 查看Redis状态
docker-compose exec redis redis-cli info
```

---

## 🛠️ 维护操作

### 日常维护
```bash
# 查看日志
docker-compose logs -f --tail=100 backend

# 清理无用镜像
docker image prune -f

# 清理无用容器
docker container prune -f

# 清理无用卷
docker volume prune -f
```

### 数据备份
```bash
# 备份数据库
docker-compose exec postgres pg_dump -U postgres model_factory > backup_$(date +%Y%m%d).sql

# 备份MinIO数据
docker-compose exec minio mc cp minio/model-factory /backup/

# 备份配置文件
tar -czf config_backup_$(date +%Y%m%d).tar.gz .env docker-compose.yml
```

### 服务升级
```bash
# 拉取最新代码
git pull origin main

# 重新构建镜像
docker-compose build

# 重启服务
docker-compose up -d
```

---

## 📞 技术支持

### 获取帮助
- **API文档**: http://localhost:8000/docs
- **系统日志**: `docker-compose logs`
- **系统监控**: `docker stats`

### 问题报告
如遇到问题，请提供以下信息：
1. 系统环境（操作系统、Docker版本）
2. 错误日志（`docker-compose logs`）
3. 复现步骤
4. 预期行为和实际行为

---

## 🎉 启动成功！

恭喜！AutoTrain 模型工厂系统已成功启动。

### 下一步操作：
1. 访问前端界面开始使用
2. 阅读用户文档了解详细功能
3. 查看API文档进行开发集成
4. 配置监控和告警系统

**祝使用愉快！** 🚀