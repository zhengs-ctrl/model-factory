"""项目模型"""

from sqlalchemy import Column, BigInteger, String, Text, JSON, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(200), unique=True, nullable=False, index=True)
    description = Column(Text, default="")
    task_type = Column(String(50), nullable=False, default="Detection")
    categories = Column(JSON, default=list)
    status = Column(String(20), nullable=False, default="active", index=True)
    auto_tune_config = Column(JSON, default=dict)
    auto_tune_state = Column(JSON, default=dict)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    datasets = relationship("Dataset", back_populates="project", cascade="all, delete-orphan",
                            foreign_keys="Dataset.project_id")
    training_tasks = relationship("TrainingTask", back_populates="project", cascade="all, delete-orphan")
    training_plans = relationship("TrainingPlan", back_populates="project", cascade="all, delete-orphan")
    model_registrations = relationship("ModelRegistration", back_populates="project", cascade="all, delete-orphan")
    model_scores = relationship("ModelScore", back_populates="project", cascade="all, delete-orphan")
    releases = relationship("Release", back_populates="project", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="project", cascade="all, delete-orphan")
