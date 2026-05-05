"""项目 Schema"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    task_type: str = "Detection"
    categories: List[str] = []


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    task_type: Optional[str] = None
    categories: Optional[List[str]] = None
    status: Optional[str] = None  # active / archived


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str
    task_type: str
    categories: List[str]
    status: str
    created_at: str
    updated_at: str


class ProjectAutoTuneConfig(BaseModel):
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


class ProjectAutoTuneUpdate(BaseModel):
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


class ProjectAutoTuneDecision(BaseModel):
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


class ProjectAutoTuneState(BaseModel):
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
    latest_decision: Optional[ProjectAutoTuneDecision] = None
    history: List[ProjectAutoTuneDecision] = Field(default_factory=list)


class ProjectAutoTuneResponse(BaseModel):
    project_id: int
    config: ProjectAutoTuneConfig
    state: ProjectAutoTuneState


class ProjectStatsResponse(ProjectResponse):
    dataset_count: int = 0
    experiment_count: int = 0
    model_count: int = 0
    best_map50: Optional[float] = None


class ProjectLeaderboardEntry(BaseModel):
    rank: int
    project_id: int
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
