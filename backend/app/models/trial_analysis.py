"""Trial LLM 分析记录"""

from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Text, JSON, Integer, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class TrialAnalysis(Base):
    __tablename__ = "trial_analyses"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    trial_id = Column(BigInteger, ForeignKey("trials.id", ondelete="CASCADE"), nullable=False, index=True)
    plan_id = Column(BigInteger, nullable=False, index=True)
    project_id = Column(BigInteger, nullable=False, index=True)

    provider = Column(String(50), nullable=False, default="zhipu")
    model = Column(String(100), nullable=False, default="")
    status = Column(String(20), nullable=False, default="pending", index=True)

    input_snapshot = Column(JSON, default=dict)
    analysis_json = Column(JSON, default=dict)

    prompt_tokens = Column(Integer, nullable=False, default=0)
    completion_tokens = Column(Integer, nullable=False, default=0)
    estimated_cost = Column(Float, nullable=False, default=0.0)

    error_message = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    finished_at = Column(DateTime)

    trial = relationship("Trial", back_populates="analyses")
