"""系统级 LLM 配置"""

from sqlalchemy import Column, BigInteger, String, DateTime
from sqlalchemy.sql import func

from .base import Base


class SystemLlmConfig(Base):
    __tablename__ = "system_llm_configs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    provider = Column(String(20), nullable=False, default="zhipu")
    api_key = Column(String(500), nullable=False, default="")
    model = Column(String(100), nullable=False, default="")
    base_url = Column(String(500), nullable=False, default="")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
