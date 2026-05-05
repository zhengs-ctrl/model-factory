"""模型测试任务与结果"""

from sqlalchemy import Column, BigInteger, String, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class ModelTestTask(Base):
    __tablename__ = "model_test_tasks"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_version_id = Column(BigInteger, ForeignKey("dataset_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    evaluation_split = Column(String(20), nullable=False, default="test")
    status = Column(String(20), nullable=False, default="pending", index=True)
    selected_model_registration_ids = Column(JSON, default=list)
    summary_json = Column(JSON, default=dict)
    error_message = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    started_at = Column(DateTime)
    finished_at = Column(DateTime)

    results = relationship("ModelTestResult", back_populates="task", cascade="all, delete-orphan")


class ModelTestResult(Base):
    __tablename__ = "model_test_results"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    task_id = Column(BigInteger, ForeignKey("model_test_tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    model_registration_id = Column(BigInteger, ForeignKey("model_registrations.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(20), nullable=False, default="pending", index=True)
    metrics_json = Column(JSON, default=dict)
    runtime_json = Column(JSON, default=dict)
    error_message = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    finished_at = Column(DateTime)

    task = relationship("ModelTestTask", back_populates="results")
