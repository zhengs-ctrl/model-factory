"""数据集 Schema"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    project_id: int
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""


class DatasetVersionResponse(BaseModel):
    id: int
    dataset_id: int
    version: str
    status: str
    total_images: int
    train_images: int
    val_images: int
    test_images: int
    total_annotations: int
    class_count: int
    class_distribution: Dict[str, int]
    size_bytes: int
    created_at: str


class DatasetResponse(BaseModel):
    id: int
    project_id: int
    name: str
    description: str
    current_version: str
    status: str
    created_at: str
    updated_at: str


class QcRecordResponse(BaseModel):
    id: int
    dataset_version_id: int
    status: str
    score: float
    total_images: int
    missing_annotations: int
    empty_images: int
    invalid_labels: int
    issues: List[Dict[str, Any]]
    created_at: str
    finished_at: Optional[str] = None


class DatasetCenterProjectOverviewItem(BaseModel):
    project_id: int
    project_name: str
    task_type: str = ""
    status: str = ""
    dataset_count: int = 0
    version_count: int = 0
    total_images: int = 0
    train_images: int = 0
    val_images: int = 0
    test_images: int = 0
    processing_versions: int = 0
    failed_versions: int = 0
    updated_at: Optional[str] = None


class DatasetCenterProjectSummary(BaseModel):
    dataset_count: int = 0
    version_count: int = 0
    total_images: int = 0
    train_images: int = 0
    val_images: int = 0
    test_images: int = 0
    total_annotations: int = 0
    class_count: int = 0
    processing_versions: int = 0
    failed_versions: int = 0
    qc_completed_count: int = 0


class DatasetCenterVersionItem(BaseModel):
    id: int
    dataset_id: int
    version: str
    status: str
    total_images: int = 0
    train_images: int = 0
    val_images: int = 0
    test_images: int = 0
    total_annotations: int = 0
    class_count: int = 0
    class_distribution: Dict[str, int] = Field(default_factory=dict)
    size_bytes: int = 0
    created_at: str
    latest_qc_status: str = ""
    latest_qc_score: Optional[float] = None


class DatasetCenterDatasetItem(BaseModel):
    id: int
    project_id: int
    name: str
    description: str = ""
    current_version: str = ""
    status: str = ""
    versions_count: int = 0
    latest_version_status: str = ""
    latest_total_images: int = 0
    latest_train_images: int = 0
    latest_val_images: int = 0
    latest_test_images: int = 0
    latest_total_annotations: int = 0
    latest_class_count: int = 0
    updated_at: str
    versions: List[DatasetCenterVersionItem] = Field(default_factory=list)


class DatasetCenterQcRecordItem(QcRecordResponse):
    dataset_id: int
    dataset_name: str
    version: str = ""


class DatasetCenterProjectMeta(BaseModel):
    id: int
    name: str
    description: str = ""
    task_type: str = ""
    status: str = ""
    updated_at: Optional[str] = None


class DatasetCenterProjectDetailResponse(BaseModel):
    project: DatasetCenterProjectMeta
    summary: DatasetCenterProjectSummary
    datasets: List[DatasetCenterDatasetItem] = Field(default_factory=list)
    recent_qc_records: List[DatasetCenterQcRecordItem] = Field(default_factory=list)


class DatasetAnnotationClassItem(BaseModel):
    id: int
    name: str
    count: int = 0


class DatasetAnnotationBox(BaseModel):
    class_id: int
    class_name: str
    x_center: float
    y_center: float
    width: float
    height: float


class DatasetAnnotationSampleItem(BaseModel):
    image_id: str
    file_name: str
    relative_path: str
    thumbnail_url: str = ""
    split: str
    has_annotations: bool = False
    annotations: List[DatasetAnnotationBox] = Field(default_factory=list)


class DatasetAnnotationSamplesResponse(BaseModel):
    dataset_id: int
    version_id: int
    version: str
    split: str
    page: int = 1
    page_size: int = 60
    total: int = 0
    splits: List[str] = Field(default_factory=list)
    classes: List[DatasetAnnotationClassItem] = Field(default_factory=list)
    samples: List[DatasetAnnotationSampleItem] = Field(default_factory=list)
