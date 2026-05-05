"""基础模型"""

from sqlalchemy import Column, BigInteger, String, Text, JSON, Boolean
from sqlalchemy.sql import func
from datetime import datetime

from .base import Base


class BaseModel(Base):
    __tablename__ = "base_models"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)          # e.g. yolo11n
    display_name = Column(String(200), nullable=False)               # e.g. YOLO11 Nano
    architecture = Column(String(50), nullable=False)                 # e.g. yolo11
    size_params = Column(String(50))                                  # e.g. 2.6M
    pretrained_source = Column(String(200))                           # e.g. coco
    task_types = Column(JSON, default=list)                           # ["Detection","Segmentation"]
    file_path = Column(String(500))                                   # MinIO key
    description = Column(Text, default="")
    is_available = Column(Boolean, default=True)
    created_at = Column(String(30), default=lambda: datetime.utcnow().isoformat())
