"""训练任务"""

from sqlalchemy import Column, BigInteger, String, Text, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class TrainingTask(Base):
    __tablename__ = "training_tasks"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, default="")
    status = Column(String(20), nullable=False, default="active", index=True)
    dataset_version_id = Column(BigInteger, ForeignKey("dataset_versions.id"), nullable=False)
    base_model_id = Column(BigInteger, ForeignKey("base_models.id"), nullable=False)
    auto_tune_config = Column(JSON, default=dict)
    auto_tune_state = Column(JSON, default=dict)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="training_tasks")
    dataset_version = relationship("DatasetVersion")
    base_model = relationship("BaseModel")
    training_plans = relationship("TrainingPlan", back_populates="task", cascade="all, delete-orphan")
