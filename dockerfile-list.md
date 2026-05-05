# ============================================
# Dockerfile 清单
# ============================================
# 需要构建的镜像列表
# 使用说明：在对应目录下运行 `docker build -t {image-name} .`

# ============================================
# 1. backend-api
# ============================================
# 位置: /home/master/model-factory/backend/
# 构建命令: docker build -t autotrain/backend-api:latest .
# 说明: FastAPI 后端服务，提供 REST API

# 现有配置:
# - 基于 python:3.12-slim
# - 安装了依赖和 uvicorn
# - 暴露 8000 端口
# - 包含了数据库连接、Redis、MinIO 集成

# ============================================
# 2. worker-orchestrator  
# ============================================
# 位置: /home/master/model-factory/orchestrator/
# 构建命令: docker build -t autotrain/worker-orchestrator:latest .
# 说明: 训练任务编排器，负责调度 training-job 和 export-job

# 现有配置:
# - 基于 python:3.12-slim
# - 安装了 docker.io、curl、celery
# - 需要 Docker socket 访问权限
# - 暴露 8080 端口（健康检查）

# ============================================
# 3. training-job
# ============================================
# 位置: /home/master/model-factory/jobs/training-job/
# 构建命令: docker build -t autotrain/training-job:latest .
# 说明: 训练任务执行容器，负责具体的模型训练

# 现有配置:
# - 基于 ultralytics-gpu:latest（包含 PyTorch、CUDA）
# - 包含训练脚本和依赖
# - 暴露 /data 目录挂载点
# - 执行完整训练流程：prepare → train → report

# ============================================
# 4. export-job (待创建)
# ============================================
# 位置: /home/master/model-factory/jobs/export-job/
# 构建命令: docker build -t autotrain/export-job:latest .
# 说明: 模型导出任务执行容器

# 待实现功能:
# - 模型格式转换 (ONNX、TensorRT 等)
# - 模型压缩 (量化、剪枝)
- 模型导出到 MinIO
- 模型元数据生成

# ============================================
# 5. benchmark-job (待创建)
# ============================================
# 位置: /home/master/model-factory/jobs/benchmark-job/
# 构建命令: docker build -t autotrain/benchmark-job:latest .
# 说明: 模型基准测试任务执行容器

# 待实现功能:
# - 模型性能测试
# - 推理速度测试
# - 准确率验证
# - 资源消耗分析

# ============================================
# 6. frontend-web (待创建)
# ============================================
# 位置: /home/master/model-factory/frontend/
# 构建命令: docker build -t autotrain/frontend-web:latest .
# 说明: Vue 3 前端应用

# 待实现 Dockerfile:
# - 基于 node:18-alpine 或 vue:3-alpine
# - 构建前端静态文件
# - 使用 nginx 静态文件服务
# - 暴露 80 端口

# ============================================
# 7. report-job (待创建)
# ============================================
# 位置: /home/master/model-factory/jobs/report-job/
# 构建命令: docker build -t autotrain/report-job:latest .
# 说明: 训练报告生成容器

# 待实现功能:
# - 生成训练过程图表
# - 创建 PDF/HTML 报告
- 报告上传到 MinIO
- 报告元数据生成