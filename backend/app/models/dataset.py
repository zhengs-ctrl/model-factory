"""数据集 + 版本 + 质检记录"""

from sqlalchemy import Column, BigInteger, Integer, String, Float, JSON, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    current_version = Column(String(20), default="")
    status = Column(String(20), nullable=False, default="active", index=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    project = relationship("Project", back_populates="datasets")
    versions = relationship("DatasetVersion", back_populates="dataset", cascade="all, delete-orphan",
                            order_by="DatasetVersion.version.desc()")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    dataset_id = Column(BigInteger, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    version = Column(String(20), nullable=False)
    status = Column(String(20), nullable=False, default="uploading")

    # 文件引用（MinIO key）
    archive_path = Column(String(500))
    data_yaml_path = Column(String(500))
    stats_path = Column(String(500))
    minio_prefix = Column(String(500))

    # 统计
    total_images = Column(Integer, default=0)
    train_images = Column(Integer, default=0)
    val_images = Column(Integer, default=0)
    test_images = Column(Integer, default=0)
    total_annotations = Column(Integer, default=0)
    class_count = Column(Integer, default=0)
    class_distribution = Column(JSON, default=dict)
    size_bytes = Column(BigInteger, default=0)

    created_at = Column(DateTime, nullable=False, server_default=func.now())

    dataset = relationship("Dataset", back_populates="versions")
    qc_records = relationship("QcRecord", back_populates="dataset_version", cascade="all, delete-orphan")


class QcRecord(Base):
    __tablename__ = "qc_records"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    dataset_version_id = Column(BigInteger, ForeignKey("dataset_versions.id", ondelete="CASCADE"),
                                 nullable=False, index=True)
    status = Column(String(20), nullable=False, default="pending")  # pending/running/completed/failed
    score = Column(Float, default=0)
    total_images = Column(Integer, default=0)
    missing_annotations = Column(Integer, default=0)
    empty_images = Column(Integer, default=0)
    invalid_labels = Column(Integer, default=0)
    issues = Column(JSON, default=list)
    report_path = Column(String(500))
    error_message = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    finished_at = Column(DateTime)

    dataset_version = relationship("DatasetVersion", back_populates="qc_records")
