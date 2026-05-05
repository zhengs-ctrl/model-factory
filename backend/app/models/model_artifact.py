"""模型产物（训练产出的 .pt 文件）"""

from sqlalchemy import Column, BigInteger, String, Float, JSON, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class ModelArtifact(Base):
    __tablename__ = "model_artifacts"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    trial_id = Column(BigInteger, ForeignKey("trials.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(200), nullable=False)
    file_type = Column(String(20), nullable=False, default="pt")  # pt / onnx / tensorrt / ncnn
    file_path = Column(String(500), nullable=False)                # MinIO key
    file_size = Column(BigInteger, default=0)
    file_md5 = Column(String(32))

    # 指标快照
    map50 = Column(Float)
    map50_95 = Column(Float)

    # 导出记录
    exports = Column(JSON, default=list)  # [{format, path, size, status}]

    created_at = Column(DateTime, nullable=False, server_default=func.now())

    trial = relationship("Trial", back_populates="artifacts")
