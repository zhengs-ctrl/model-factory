"""发布审批"""

from sqlalchemy import Column, BigInteger, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .base import Base


class Release(Base):
    __tablename__ = "releases"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_id = Column(BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    model_registration_id = Column(BigInteger, ForeignKey("model_registrations.id"), nullable=False)

    version = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default="pending", index=True)  # pending/approved/rejected

    notes = Column(Text, default="")
    requester = Column(String(100))
    reviewer = Column(String(100))
    review_notes = Column(Text)
    reviewed_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    project = relationship("Project", back_populates="releases")
