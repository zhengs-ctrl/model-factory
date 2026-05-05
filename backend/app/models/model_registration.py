"""模型注册"""

from sqlalchemy import Column, BigInteger, String, Float, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class ModelRegistration(Base):
    __tablename__ = "model_registrations"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    artifact_id = Column(BigInteger, ForeignKey("model_artifacts.id"), nullable=False)
    trial_id = Column(BigInteger, ForeignKey("trials.id"))

    version = Column(String(50), nullable=False)           # e.g. v1.0
    name = Column(String(200), nullable=False)
    base_model = Column(String(50))
    status = Column(String(20), nullable=False, default="testing", index=True)  # testing/verified/deployed/deprecated

    # 指标
    map50 = Column(Float, nullable=False)
    map50_95 = Column(Float)
    precision = Column(Float)
    recall = Column(Float)
    f1 = Column(Float)

    # 文件
    weight_path = Column(String(500))
    weight_size = Column(BigInteger, default=0)
    export_formats = Column(JSON, default=list)

    tags = Column(JSON, default=list)
    notes = Column(Text, default="")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="model_registrations")
    scores = relationship("ModelScore", back_populates="registration", cascade="all, delete-orphan")
