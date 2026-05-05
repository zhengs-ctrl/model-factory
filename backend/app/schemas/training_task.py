"""训练任务 Schema"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class TrainingTaskCreate(BaseModel):
    project_id: int
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    dataset_version_id: int
    base_model_id: int


class TrainingTaskUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    status: Optional[str] = None
    dataset_version_id: Optional[int] = None
    base_model_id: Optional[int] = None


class TrainingTaskResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: str
    status: str
    dataset_version_id: int
    base_model_id: int
    created_at: str
    updated_at: str


class TrainingTaskAutoTuneChannelConfig(BaseModel):
    enabled: bool = False
    target_metric: str = "map50"
    max_rounds: int = Field(default=10, ge=1, le=200)
    max_budget_minutes: Optional[int] = Field(default=1440, ge=1, le=60 * 24 * 365)
    no_improve_rounds: int = Field(default=3, ge=1, le=50)
    improvement_threshold: float = Field(default=0.001, ge=0.0, le=1.0)
    concurrency_limit: int = Field(default=1, ge=1, le=1)
    baseline_mode: str = "best_trial"
    dataset_policy: str = "latest"
    naming_mode: str = "family"
    training_mode: str = "standard"
    init_source_type: str = "base_model"
    init_source_trial_id: Optional[int] = None
    teacher_source_type: str = "project_best"
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    distill_config: Dict[str, Any] = Field(default_factory=dict)


class TrainingTaskAutoTuneConfig(BaseModel):
    standard: TrainingTaskAutoTuneChannelConfig = Field(default_factory=TrainingTaskAutoTuneChannelConfig)
    distill: TrainingTaskAutoTuneChannelConfig = Field(default_factory=lambda: TrainingTaskAutoTuneChannelConfig(training_mode="distill"))


class TrainingTaskAutoTuneChannelUpdate(BaseModel):
    enabled: Optional[bool] = None
    target_metric: Optional[str] = None
    max_rounds: Optional[int] = Field(default=None, ge=1, le=200)
    max_budget_minutes: Optional[int] = Field(default=None, ge=1, le=60 * 24 * 365)
    no_improve_rounds: Optional[int] = Field(default=None, ge=1, le=50)
    improvement_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    concurrency_limit: Optional[int] = Field(default=None, ge=1, le=1)
    baseline_mode: Optional[str] = None
    dataset_policy: Optional[str] = None
    naming_mode: Optional[str] = None
    init_source_type: Optional[str] = None
    init_source_trial_id: Optional[int] = None
    teacher_source_type: Optional[str] = None
    teacher_base_model_id: Optional[int] = None
    teacher_trial_id: Optional[int] = None
    distill_config: Optional[Dict[str, Any]] = None


class TrainingTaskAutoTuneUpdate(BaseModel):
    standard: Optional[TrainingTaskAutoTuneChannelUpdate] = None
    distill: Optional[TrainingTaskAutoTuneChannelUpdate] = None
    enabled: Optional[bool] = None
    target_metric: Optional[str] = None
    max_rounds: Optional[int] = Field(default=None, ge=1, le=200)
    max_budget_minutes: Optional[int] = Field(default=None, ge=1, le=60 * 24 * 365)
    no_improve_rounds: Optional[int] = Field(default=None, ge=1, le=50)
    improvement_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    concurrency_limit: Optional[int] = Field(default=None, ge=1, le=1)
    baseline_mode: Optional[str] = None
    dataset_policy: Optional[str] = None
    naming_mode: Optional[str] = None


class TrainingTaskAutoTuneDecision(BaseModel):
    round: int = 0
    status: str = ""
    summary: str = ""
    expected_gain: str = ""
    stop_reason: str = ""
    warnings: List[str] = Field(default_factory=list)
    risk_notes: List[str] = Field(default_factory=list)
    recommended_config: Dict[str, Any] = Field(default_factory=dict)
    comparison_rows: List[Dict[str, Any]] = Field(default_factory=list)
    generated_plan_id: Optional[int] = None
    baseline_plan_id: Optional[int] = None
    baseline_trial_id: Optional[int] = None
    created_at: Optional[str] = None


class TrainingTaskAutoTuneChannelState(BaseModel):
    status: str = "idle"
    round: int = 0
    started_at: Optional[str] = None
    last_run_at: Optional[str] = None
    last_completed_at: Optional[str] = None
    last_reason: str = ""
    last_error: str = ""
    active_plan_id: Optional[int] = None
    latest_generated_plan_id: Optional[int] = None
    best_trial_id: Optional[int] = None
    best_map50: Optional[float] = None
    baseline_plan_id: Optional[int] = None
    baseline_trial_id: Optional[int] = None
    latest_dataset_version_id: Optional[int] = None
    current_family_name: str = ""
    no_improve_rounds_count: int = 0
    last_evaluated_plan_id: Optional[int] = None
    latest_decision: Optional[TrainingTaskAutoTuneDecision] = None
    history: List[TrainingTaskAutoTuneDecision] = Field(default_factory=list)


class TrainingTaskAutoTuneState(BaseModel):
    standard: TrainingTaskAutoTuneChannelState = Field(default_factory=TrainingTaskAutoTuneChannelState)
    distill: TrainingTaskAutoTuneChannelState = Field(default_factory=TrainingTaskAutoTuneChannelState)


class TrainingTaskAutoTuneResponse(BaseModel):
    task_id: int
    config: TrainingTaskAutoTuneConfig
    state: TrainingTaskAutoTuneState


class TrainingTaskLeaderboardEntry(BaseModel):
    rank: int
    task_id: int
    task_name: str
    plan_id: int
    plan_name: str
    strategy: str
    training_mode: str = "standard"
    dataset_version_id: int
    base_model_id: int
    trial_id: int
    exp_no: str
    status: str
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


class TrainingCenterProjectOverviewItem(BaseModel):
    project_id: int
    project_name: str
    task_type: str = ""
    status: str = ""
    task_count: int = 0
    plan_count: int = 0
    trial_count: int = 0
    running_trial_count: int = 0
    completed_trial_count: int = 0
    failed_trial_count: int = 0
    best_map50: Optional[float] = None
    updated_at: Optional[str] = None


class TrainingCenterProjectSummary(BaseModel):
    task_count: int = 0
    plan_count: int = 0
    trial_count: int = 0
    running_trial_count: int = 0
    completed_trial_count: int = 0
    failed_trial_count: int = 0
    best_map50: Optional[float] = None
    best_map50_95: Optional[float] = None
    best_precision: Optional[float] = None
    best_recall: Optional[float] = None


class TrainingCenterTaskItem(BaseModel):
    id: int
    project_id: int
    name: str
    description: str = ""
    status: str = ""
    dataset_version_id: int
    base_model_id: int
    plan_count: int = 0
    trial_count: int = 0
    running_trial_count: int = 0
    completed_trial_count: int = 0
    failed_trial_count: int = 0
    best_trial_id: Optional[int] = None
    best_map50: Optional[float] = None
    best_map50_95: Optional[float] = None
    best_precision: Optional[float] = None
    best_recall: Optional[float] = None
    latest_trial_id: Optional[int] = None
    latest_trial_status: str = ""
    auto_tune_enabled: bool = False
    auto_tune_status: str = ""
    updated_at: Optional[str] = None


class TrainingCenterProjectMeta(BaseModel):
    id: int
    name: str
    description: str = ""
    task_type: str = ""
    status: str = ""
    updated_at: Optional[str] = None


class TrainingCenterProjectDetailResponse(BaseModel):
    project: TrainingCenterProjectMeta
    summary: TrainingCenterProjectSummary
    tasks: List[TrainingCenterTaskItem] = Field(default_factory=list)
    leaderboard: List[TrainingTaskLeaderboardEntry] = Field(default_factory=list)
