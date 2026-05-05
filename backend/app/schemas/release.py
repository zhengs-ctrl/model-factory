"""报告 + 发布 Schema"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ReportCreate(BaseModel):
    project_id: int
    task_id: int
    name: str = Field(..., min_length=1, max_length=200)
    trial_ids: List[int]


class ReportResponse(BaseModel):
    id: int
    project_id: int
    task_id: Optional[int] = None
    name: str
    task_name_snapshot: str = ""
    status: str
    trial_ids: List[int]
    summary_json: dict = {}
    html_path: Optional[str] = None
    pdf_path: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None
    finished_at: Optional[str] = None


class ReleaseCreate(BaseModel):
    project_id: int
    model_registration_id: int
    version: str = Field(..., min_length=1, max_length=50)
    notes: str = ""
    requester: str = ""


class ReleaseResponse(BaseModel):
    id: int
    project_id: int
    model_registration_id: int
    version: str
    status: str
    notes: str
    requester: Optional[str] = None
    reviewer: Optional[str] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[str] = None
    created_at: str
