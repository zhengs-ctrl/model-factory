"""实验对比 Schema"""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


ComparisonMode = Literal["task_trials", "project_tasks"]
TaskSelectionMode = Literal["best_trial", "latest_completed"]


class ExperimentComparisonTaskTrialItem(BaseModel):
    selection_key: str
    trial_id: int
    plan_id: int
    task_id: int
    project_id: int
    project_name: str
    task_name: str
    plan_name: str
    exp_no: str
    status: str
    training_mode: str = "standard"
    base_model_id: int
    base_model_name: str = ""
    dataset_version_id: int
    dataset_version_label: str = ""
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    duration_sec: Optional[int] = None
    gpu_ids: List[int] = Field(default_factory=list)
    world_size: int = 1
    lineage_summary: str = ""
    config: Dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class ExperimentComparisonProjectTaskItem(BaseModel):
    selection_key: str
    task_id: int
    project_id: int
    project_name: str
    task_name: str
    task_status: str
    trial_id: Optional[int] = None
    plan_id: Optional[int] = None
    plan_name: str = ""
    exp_no: str = ""
    status: str = ""
    training_mode: str = "standard"
    base_model_id: int
    base_model_name: str = ""
    dataset_version_id: int
    dataset_version_label: str = ""
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    duration_sec: Optional[int] = None
    gpu_ids: List[int] = Field(default_factory=list)
    world_size: int = 1
    lineage_summary: str = ""
    selection_mode: TaskSelectionMode = "best_trial"
    config: Dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class ExperimentComparisonSummaryCard(BaseModel):
    key: str
    label: str
    value: str
    tone: str = "info"


class ExperimentComparisonMetricRow(BaseModel):
    metric: str
    label: str
    values: Dict[str, Any] = Field(default_factory=dict)
    best_key: Optional[str] = None


class ExperimentComparisonParameterRow(BaseModel):
    parameter: str
    label: str
    category: str = "advanced"
    values: Dict[str, Any] = Field(default_factory=dict)
    has_difference: bool = False


class ExperimentComparisonRuntimeRow(BaseModel):
    field: str
    label: str
    values: Dict[str, Any] = Field(default_factory=dict)


class ExperimentComparisonResponse(BaseModel):
    compare_mode: ComparisonMode
    total_selected: int
    selection_rows: List[Dict[str, Any]] = Field(default_factory=list)
    summary_cards: List[ExperimentComparisonSummaryCard] = Field(default_factory=list)
    metric_rows: List[ExperimentComparisonMetricRow] = Field(default_factory=list)
    parameter_rows: List[ExperimentComparisonParameterRow] = Field(default_factory=list)
    runtime_rows: List[ExperimentComparisonRuntimeRow] = Field(default_factory=list)


class CompareTaskTrialsRequest(BaseModel):
    trial_ids: List[int] = Field(default_factory=list, min_length=1, max_length=5)


class CompareProjectTasksRequest(BaseModel):
    task_ids: List[int] = Field(default_factory=list, min_length=1, max_length=5)
    selection_mode: TaskSelectionMode = "best_trial"
