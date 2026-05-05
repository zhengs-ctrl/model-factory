"""系统设置 Schema"""

from typing import Optional

from pydantic import BaseModel, Field


class WorkspaceOverviewCounts(BaseModel):
    datasets: int = 0
    projects: int = 0
    training_tasks: int = 0
    running_trials: int = 0


class WorkspaceDatasetItem(BaseModel):
    id: int
    project_id: int
    project_name: str = ""
    name: str
    current_version: str = ""
    latest_version_status: str = ""
    updated_at: Optional[str] = None


class WorkspaceProjectItem(BaseModel):
    id: int
    name: str
    task_type: str = ""
    status: str = ""
    description: str = ""
    updated_at: Optional[str] = None


class WorkspaceTrainingTaskItem(BaseModel):
    id: int
    project_id: int
    project_name: str = ""
    name: str
    status: str = ""
    dataset_version_id: Optional[int] = None
    dataset_version_label: str = ""
    base_model_id: Optional[int] = None
    base_model_label: str = ""
    updated_at: Optional[str] = None


class WorkspaceRunningTrialItem(BaseModel):
    id: int
    exp_no: str
    status: str = ""
    plan_id: int
    plan_name: str = ""
    project_id: Optional[int] = None
    project_name: str = ""
    task_id: Optional[int] = None
    task_name: str = ""
    started_at: Optional[str] = None
    created_at: Optional[str] = None


class WorkspaceOverviewResponse(BaseModel):
    counts: WorkspaceOverviewCounts
    recent_datasets: list[WorkspaceDatasetItem] = Field(default_factory=list)
    recent_projects: list[WorkspaceProjectItem] = Field(default_factory=list)
    recent_training_tasks: list[WorkspaceTrainingTaskItem] = Field(default_factory=list)
    running_trials: list[WorkspaceRunningTrialItem] = Field(default_factory=list)


class LlmConfigResponse(BaseModel):
    provider: str
    model: str
    base_url: str
    api_key_masked: str = ""
    has_api_key: bool = False
    enabled: bool = False
    source: str = "environment"
    updated_at: Optional[str] = None


class LlmConfigUpdateRequest(BaseModel):
    provider: str = Field(..., min_length=1, max_length=20)
    api_key: Optional[str] = Field(default=None, max_length=500)
    model: str = Field(..., min_length=1, max_length=100)
    base_url: str = Field(..., min_length=1, max_length=500)


class LlmConfigUpdateResponse(LlmConfigResponse):
    message: str
    restart_requested: bool = True


class LlmConnectivityTestResponse(BaseModel):
    ok: bool = False
    provider: str = ""
    model: str = ""
    base_url: str = ""
    auth_method: str = ""
    status_code: Optional[int] = None
    category: str = ""
    message: str = ""
    raw_code: Optional[str] = None
