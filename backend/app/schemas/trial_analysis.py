"""Trial LLM 分析 Schema"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional


class TrialAnalysisRecommendation(BaseModel):
    parameter: str
    direction: str = ""
    reason: str = ""
    expected_effect: str = ""


class TrialAnalysisResponse(BaseModel):
    id: Optional[int] = None
    trial_id: int
    plan_id: int
    project_id: int
    provider: str = "zhipu"
    model: str = ""
    status: str
    summary: str = ""
    diagnosis: str = ""
    confidence: str = ""
    recommendations: List[TrialAnalysisRecommendation] = Field(default_factory=list)
    next_config: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    input_snapshot: Dict[str, Any] = Field(default_factory=dict)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost: float = 0.0
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    finished_at: Optional[str] = None


class LlmUsageResponse(BaseModel):
    enabled: bool
    provider: str = "zhipu"
    model: str = ""
    total_analyses: int = 0
    completed_analyses: int = 0
    failed_analyses: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost: float = 0.0
