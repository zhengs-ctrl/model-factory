"""训练计划"""

from sqlalchemy import Column, BigInteger, String, Integer, Float, JSON, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class TrainingPlan(Base):
    __tablename__ = "training_plans"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(BigInteger, ForeignKey("training_tasks.id", ondelete="SET NULL"), index=True)
    name = Column(String(200), nullable=False)
    dataset_version_id = Column(BigInteger, ForeignKey("dataset_versions.id"), nullable=False)
    base_model_id = Column(BigInteger, ForeignKey("base_models.id"), nullable=False)
    strategy = Column(String(30), nullable=False, default="single")  # single / grid_search / random_search / bayes_search / glm_bayes_search
    status = Column(String(20), nullable=False, default="draft", index=True)  # draft/running/completed/failed/paused

    # 训练配置
    config = Column(JSON, nullable=False, default=dict)  # {epochs, imgsz, batch, lr0, optimizer, ...}
    gpu_ids = Column(JSON, default=list)
    max_parallel_trials = Column(Integer, default=1)

    # 搜索模式使用
    search_space = Column(JSON, default=dict)
    hybrid_state = Column(JSON, default=dict)
    max_trials = Column(Integer)
    max_duration_minutes = Column(Integer)

    completed_trials = Column(Integer, default=0)
    total_trials = Column(Integer, default=1)
    best_map50 = Column(Float)
    best_trial_id = Column(BigInteger)
    source_type = Column(String(30), nullable=False, default="manual")
    source_project_auto_tune_round = Column(Integer)
    source_plan_id = Column(BigInteger)
    source_trial_id = Column(BigInteger)
    training_mode = Column(String(20), nullable=False, default="standard")  # standard / finetune / distill
    init_source_type = Column(String(30), nullable=False, default="base_model")  # base_model / trial_artifact
    init_source_trial_id = Column(BigInteger)
    teacher_source_type = Column(String(30))  # base_model / trial_artifact / project_best
    teacher_base_model_id = Column(BigInteger)
    teacher_trial_id = Column(BigInteger)
    freeze_mode = Column(String(20), nullable=False, default="none")  # none / backbone / head / custom
    freeze_layers = Column(JSON, default=list)
    distill_config = Column(JSON, default=dict)

    notes = Column(Text, default="")
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="training_plans")
    task = relationship("TrainingTask", back_populates="training_plans")
    trials = relationship("Trial", back_populates="plan", cascade="all, delete-orphan",
                          order_by="Trial.exp_no")


class Trial(Base):
    __tablename__ = "trials"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    plan_id = Column(BigInteger, ForeignKey("training_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    exp_no = Column(String(30), nullable=False)            # e.g. T001
    status = Column(String(20), nullable=False, default="queued", index=True)  # queued/running/completed/failed/cancelled

    # 该 trial 的配置（可能跟 plan 不同，grid_search 每个不同）
    config = Column(JSON, nullable=False, default=dict)

    # 训练资源
    gpu_id = Column(Integer)
    gpu_ids = Column(JSON, default=list)
    world_size = Column(Integer, default=1)
    container_id = Column(String(100))  # Docker container ID
    celery_task_id = Column(String(100))

    # 指标（训练完成后填充）
    map50 = Column(Float)
    map50_95 = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1 = Column(Float)
    per_class_ap = Column(JSON, default=dict)

    # 文件引用（MinIO keys）
    log_path = Column(String(500))
    results_csv_path = Column(String(500))
    best_weight_path = Column(String(500))
    last_weight_path = Column(String(500))
    curves_dir = Column(String(500))

    # 时间
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    heartbeat_at = Column(DateTime)
    duration_sec = Column(Integer)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    # 错误
    error_message = Column(Text)
    exit_code = Column(Integer)

    plan = relationship("TrainingPlan", back_populates="trials")
    artifacts = relationship("ModelArtifact", back_populates="trial", cascade="all, delete-orphan")
    analyses = relationship("TrialAnalysis", back_populates="trial", cascade="all, delete-orphan")
