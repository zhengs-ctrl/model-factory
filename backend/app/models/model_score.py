"""模型评分记录"""

from sqlalchemy import Column, BigInteger, String, Float, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class ModelScore(Base):
    __tablename__ = "model_scores"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    registration_id = Column(BigInteger, ForeignKey("model_registrations.id", ondelete="CASCADE"), nullable=False, index=True)
    trial_id = Column(BigInteger, ForeignKey("trials.id"), index=True)

    status = Column(String(20), nullable=False, default="pending", index=True)
    accuracy_score = Column(Float, nullable=False, default=0.0)
    engineering_score = Column(Float, nullable=False, default=0.0)
    total_score = Column(Float, nullable=False, default=0.0)

    weights = Column(JSON, default=dict)
    metrics_snapshot = Column(JSON, default=dict)
    benchmark_snapshot = Column(JSON, default=dict)
    error_message = Column(Text)

    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    finished_at = Column(DateTime)

    project = relationship("Project", back_populates="model_scores")
    registration = relationship("ModelRegistration", back_populates="scores")
