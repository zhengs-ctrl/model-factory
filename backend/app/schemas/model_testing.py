"""模型测试与单图试用 Schema"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ModelTestTaskCreate(BaseModel):
    project_id: int
    dataset_version_id: int
    evaluation_split: str = Field(default="test", pattern="^(test|val)$")
    name: str = Field(..., min_length=1, max_length=200)
    model_registration_ids: List[int] = Field(default_factory=list, min_length=1)
    task_kind: str = Field(default="evaluation", min_length=1, max_length=50)
    target_registration_id: Optional[int] = None


class ModelTestTaskResponse(BaseModel):
    id: int
    project_id: int
    dataset_version_id: int
    name: str
    evaluation_split: str
    status: str
    selected_model_registration_ids: List[int] = Field(default_factory=list)
    summary_json: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class ModelTestResultResponse(BaseModel):
    id: int
    task_id: int
    model_registration_id: int
    model_name: str
    model_version: str
    model_status: str
    trial_id: Optional[int] = None
    status: str
    metrics_json: Dict[str, Any] = Field(default_factory=dict)
    runtime_json: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    finished_at: Optional[str] = None


class SingleImageInferenceModelResult(BaseModel):
    model_registration_id: int
    model_name: str
    model_version: str
    status: str
    runtime_json: Dict[str, Any] = Field(default_factory=dict)
    detections: List[Dict[str, Any]] = Field(default_factory=list)
    annotated_image_base64: str = ""
    error_message: Optional[str] = None


class SingleImageInferenceResponse(BaseModel):
    project_id: int
    image_name: str
    image_size_bytes: int
    confidence: float
    iou: float
    imgsz: int
    results: List[SingleImageInferenceModelResult] = Field(default_factory=list)
