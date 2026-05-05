"""报告"""

from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id = Column(BigInteger, ForeignKey("training_tasks.id", ondelete="SET NULL"), index=True)
    name = Column(String(200), nullable=False)
    task_name_snapshot = Column(String(200), default="")
    status = Column(String(20), nullable=False, default="pending")  # pending/completed/failed

    # 包含的 trial IDs
    trial_ids = Column(JSON, nullable=False, default=list)
    summary_json = Column(JSON, default=dict)

    # 文件
    html_path = Column(String(500))
    pdf_path = Column(String(500))

    error_message = Column(Text)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
    finished_at = Column(DateTime)

    project = relationship("Project", back_populates="reports")
