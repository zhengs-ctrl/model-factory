"""模型产物 + 注册 + 评分 Schema"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class ModelArtifactResponse(BaseModel):
    id: int
    trial_id: int
    project_id: int
    name: str
    file_type: str
    file_path: str
    file_size: int
    map50: Optional[float] = None
    map50_95: Optional[float] = None
    exports: List[Dict[str, Any]] = []
    created_at: str


class ModelRegistrationCreate(BaseModel):
    project_id: int
    artifact_id: int
    version: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=200)
    notes: str = ""
    tags: List[str] = []


class ModelRegistrationResponse(BaseModel):
    id: int
    project_id: int
    artifact_id: int
    trial_id: Optional[int] = None
    version: str
    name: str
    base_model: Optional[str] = None
    status: str
    map50: float
    map50_95: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    weight_path: Optional[str] = None
    weight_size: int = 0
    export_formats: List[str] = []
    tags: List[str] = []
    notes: str
    latest_score_summary: Optional["ModelScoreSummaryResponse"] = None
    created_at: str
    updated_at: str


class ModelStatusUpdate(BaseModel):
    status: str  # testing → verified → deployed → deprecated
    notes: Optional[str] = None


class ModelScoreSummaryResponse(BaseModel):
    id: int
    status: str
    accuracy_score: float
    engineering_score: float
    total_score: float
    created_at: str
    updated_at: str
    finished_at: Optional[str] = None
    error_message: Optional[str] = None


class ModelScoreResponse(ModelScoreSummaryResponse):
    project_id: int
    registration_id: int
    trial_id: Optional[int] = None
    model_name: str
    model_version: str
    model_status: str
    base_model: Optional[str] = None
    weights: Dict[str, Any] = {}
    metrics_snapshot: Dict[str, Any] = {}
    benchmark_snapshot: Dict[str, Any] = {}


ModelRegistrationResponse.model_rebuild()
