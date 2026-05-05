"""训练计划 + Trial Schema"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator

TRAINING_MODES = {"standard", "finetune", "distill"}
STRATEGIES = {"single", "grid_search", "random_search", "bayes_search", "glm_bayes_search"}
INIT_SOURCE_TYPES = {"base_model", "trial_artifact"}
TEACHER_SOURCE_TYPES = {"base_model", "trial_artifact", "project_best"}
FREEZE_MODES = {"none", "backbone", "head", "custom"}


class TrainingConfig(BaseModel):
    epochs: int = 100
    imgsz: int = 640
    batch: int = 16
    lr0: Optional[float] = None
    optimizer: Optional[str] = None
    mosaic: Optional[float] = None
    mixup: Optional[float] = None
    patience: Optional[int] = None
    seed: Optional[int] = None

    model_config = {"extra": "allow"}


class DistillConfig(BaseModel):
    enabled: bool = False
    distill_loss_weight: float = 0.5
    logits_weight: float = 1.0
    feature_weight: float = 0.0
    temperature: float = 1.0

    model_config = {"extra": "allow"}


class TrainingPlanCreate(BaseModel):
    project_id: int
    task_id: int
    name: str = Field(..., min_length=1, max_length=200)
    dataset_version_id: int
    base_model_id: int
    strategy: str = "single"  # single / grid_search / random_search / bayes_search / glm_bayes_search
    training_mode: str = "standard"  # standard / finetune / distill
    gpu_ids: List[int] = Field(default_factory=list)
    max_parallel_trials: Optional[int] = None
    config: TrainingConfig
    search_space: Dict[str, Any] = Field(default_factory=dict)
    max_trials: Optional[int] = None
    max_duration_minutes: Optional[int] = None
    init_source_type: str = "base_model"  # base_model / trial_artifact
    init_source_trial_id: Optional[int] = None
    teacher_source_type: Optional[str] = None  # base_model / trial_artifact / project_best
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    freeze_mode: str = "none"  # none / backbone / head / custom
    freeze_layers: List[str] = Field(default_factory=list)
    distill_config: DistillConfig = Field(default_factory=DistillConfig)
    notes: str = ""

    @model_validator(mode="after")
    def validate_search(self):
        if not self.gpu_ids:
            raise ValueError("至少选择一张 GPU")
        if self.strategy not in STRATEGIES:
            raise ValueError("不支持的训练策略")
        if self.training_mode not in TRAINING_MODES:
            raise ValueError("不支持的训练模式")
        if self.init_source_type not in INIT_SOURCE_TYPES:
            raise ValueError("不支持的初始化权重来源")
        if self.freeze_mode not in FREEZE_MODES:
            raise ValueError("不支持的冻结策略")
        if self.teacher_source_type and self.teacher_source_type not in TEACHER_SOURCE_TYPES:
            raise ValueError("不支持的 teacher 来源")
        if self.training_mode in {"finetune", "distill"} and self.strategy != "single":
            raise ValueError("微调和蒸馏模式当前仅支持单次训练")
        if self.training_mode == "standard":
            self.init_source_type = "base_model"
            self.init_source_trial_id = None
            self.teacher_source_type = None
            self.teacher_base_model_id = None
            self.teacher_trial_id = None
            self.freeze_mode = "none"
            self.freeze_layers = []
        if self.init_source_type == "trial_artifact" and not self.init_source_trial_id:
            raise ValueError("选择历史 Trial 初始化时必须指定 init_source_trial_id")
        if self.init_source_type == "base_model":
            self.init_source_trial_id = None
        if self.freeze_mode != "custom":
            self.freeze_layers = []
        if self.freeze_mode == "custom" and not self.freeze_layers and self.training_mode == "finetune":
            raise ValueError("自定义冻结模式必须填写冻结层")
        if self.training_mode == "distill":
            if not self.teacher_source_type:
                raise ValueError("蒸馏模式必须指定 teacher 来源")
            if self.teacher_source_type == "base_model" and not self.teacher_base_model_id:
                raise ValueError("手动 teacher 为基础模型时必须指定 teacher_base_model_id")
            if self.teacher_source_type == "trial_artifact" and not self.teacher_trial_id:
                raise ValueError("teacher 来源为历史 Trial 时必须指定 teacher_trial_id")
        else:
            self.teacher_source_type = None
            self.teacher_base_model_id = None
            self.teacher_trial_id = None
            self.distill_config.enabled = False
        if self.strategy == "single":
            return self
        if self.max_parallel_trials is not None and self.max_parallel_trials > len(self.gpu_ids):
            raise ValueError("最大并发 Trial 数不能超过所选 GPU 数")
        if self.strategy in {"grid_search", "random_search", "bayes_search", "glm_bayes_search"} and not self.search_space:
            raise ValueError("搜索模式必须配置搜索空间")
        if self.strategy in {"random_search", "bayes_search", "glm_bayes_search"} and not self.max_trials and not self.max_duration_minutes:
            raise ValueError("随机搜索和贝叶斯搜索至少需要配置最大 Trial 数或最大时长")
        return self


class TrainingPlanUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    notes: Optional[str] = None
    config: Optional[TrainingConfig] = None
    training_mode: Optional[str] = None
    init_source_type: Optional[str] = None
    init_source_trial_id: Optional[int] = None
    teacher_source_type: Optional[str] = None
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    freeze_mode: Optional[str] = None
    freeze_layers: Optional[List[str]] = None
    distill_config: Optional[DistillConfig] = None


class TrainingPlanResponse(BaseModel):
    id: int
    project_id: int
    task_id: Optional[int] = None
    name: str
    dataset_version_id: int
    base_model_id: int
    strategy: str
    training_mode: str = "standard"
    gpu_ids: List[int]
    max_parallel_trials: int
    status: str
    config: Dict[str, Any]
    oom_policy: Dict[str, Any] = Field(default_factory=dict)
    search_space: Dict[str, Any]
    hybrid_state: Dict[str, Any] = Field(default_factory=dict)
    max_trials: Optional[int] = None
    max_duration_minutes: Optional[int] = None
    completed_trials: int
    total_trials: int
    best_map50: Optional[float] = None
    best_trial_id: Optional[int] = None
    source_type: str = "manual"
    source_project_auto_tune_round: Optional[int] = None
    source_plan_id: Optional[int] = None
    source_trial_id: Optional[int] = None
    init_source_type: str = "base_model"
    init_source_trial_id: Optional[int] = None
    teacher_source_type: Optional[str] = None
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    freeze_mode: str = "none"
    freeze_layers: List[str] = Field(default_factory=list)
    distill_config: Dict[str, Any] = Field(default_factory=dict)
    init_source_summary: str = ""
    teacher_source_summary: str = ""
    lineage_summary: str = ""
    notes: str
    created_at: str
    updated_at: str


class TrialResponse(BaseModel):
    id: int
    plan_id: int
    project_id: int
    task_id: Optional[int] = None
    exp_no: str
    status: str
    training_mode: str = "standard"
    init_source_summary: str = ""
    teacher_source_summary: str = ""
    lineage_summary: str = ""
    live_status: Optional[str] = None
    live_message: Optional[str] = None
    live_progress: Optional[float] = None
    live_updated_at: Optional[str] = None
    config: Dict[str, Any]
    oom_policy: Dict[str, Any] = Field(default_factory=dict)
    oom_retry_count: int = 0
    oom_recovered: bool = False
    oom_last_reason: Optional[str] = None
    effective_config: Dict[str, Any] = Field(default_factory=dict)
    oom_events: List[Dict[str, Any]] = Field(default_factory=list)
    gpu_id: Optional[int] = None
    gpu_ids: Optional[List[int]] = None
    world_size: Optional[int] = None
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    duration_sec: Optional[int] = None
    error_message: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    created_at: str


class LeaderboardEntry(BaseModel):
    rank: int
    trial_id: int
    exp_no: str
    status: str
    training_mode: str = "standard"
    lineage_summary: str = ""
    gpu_id: Optional[int] = None
    gpu_ids: List[int] = Field(default_factory=list)
    world_size: int = 1
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    duration_sec: Optional[int] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class HybridOptimizationResponse(BaseModel):
    source_trial_id: int
    source_plan_id: int
    analysis_id: int
    plan_name: str
    strategy: str = "glm_bayes_search"
    training_mode: str = "standard"
    project_id: int
    task_id: Optional[int] = None
    dataset_version_id: int
    base_model_id: int
    gpu_ids: List[int] = Field(default_factory=list)
    max_parallel_trials: int = 1
    max_trials: Optional[int] = None
    max_duration_minutes: Optional[int] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    search_space: Dict[str, Any] = Field(default_factory=dict)
    init_source_type: str = "base_model"
    init_source_trial_id: Optional[int] = None
    teacher_source_type: Optional[str] = None
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    freeze_mode: str = "none"
    freeze_layers: List[str] = Field(default_factory=list)
    distill_config: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    startable: bool = True
    created_plan_id: Optional[int] = None
    started: bool = False
