"""通用 Schema"""

from pydantic import BaseModel, Field
from typing import TypeVar, Generic, List, Optional
from datetime import datetime, timezone

T = TypeVar("T")


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(20, ge=1, le=100, description="每页数量")


class PaginatedResponse(BaseModel, Generic[T]):
    total: int
    items: List[T]
    page: int = 1
    page_size: int = 20


class MessageResponse(BaseModel):
    message: str
    id: Optional[int] = None


class SortParams(BaseModel):
    sort_by: str = "created_at"
    sort_order: str = "desc"  # asc / desc


def to_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if not isinstance(dt, datetime):
        return str(dt)
    if dt.tzinfo is None:
        # 历史表结构大量使用无时区 TIMESTAMP，但写入值实际按 UTC 生成。
        # 这里显式补回 UTC，避免前端将其误判为本地时间导致 8 小时偏差。
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()
