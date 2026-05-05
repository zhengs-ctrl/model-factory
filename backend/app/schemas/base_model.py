"""基础模型 Schema"""

from pydantic import BaseModel, Field
from typing import List, Optional


class BaseModelCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    display_name: str = Field(..., min_length=1, max_length=200)
    architecture: str
    size_params: str = ""
    pretrained_source: str = ""
    task_types: List[str] = []
    file_path: str = ""
    description: str = ""


class BaseModelUpdate(BaseModel):
    display_name: Optional[str] = None
    description: Optional[str] = None
    task_types: Optional[List[str]] = None
    is_available: Optional[bool] = None


class BaseModelResponse(BaseModel):
    id: int
    name: str
    display_name: str
    architecture: str
    size_params: str
    pretrained_source: str
    task_types: List[str]
    file_path: str
    description: str
    is_available: bool
    created_at: str
